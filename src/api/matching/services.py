from django.db import IntegrityError, transaction
from django.utils import timezone

from accounts.models import User
from common.exceptions import ApiError
from matching import selectors
from matching.models import JoinProposal, JoinRequest, MatchStatus
from notifications import messages
from notifications import services as notification_services
from notifications.models import NotificationLog
from recruitment.models import RecruitmentPost

Kind = NotificationLog.Kind


def create_join_request(user, post_id, message):
    post = _get_post(post_id)
    if post.author_id == user.pk:
        raise ApiError("OWN_POST", "내 모집글에는 요청할 수 없습니다.", 400)
    _check_open(post)
    _check_not_member(post.pk, user.pk)
    try:
        with transaction.atomic():
            join_request = JoinRequest.objects.create(
                post=post, applicant=user, message=message, status=MatchStatus.PENDING
            )
            log = notification_services.open_log(Kind.JOIN_REQUEST, post.author, join_request=join_request)
    except IntegrityError as error:
        if "join_requests_pending_uniq" not in str(error):
            raise
        raise ApiError("DUPLICATE_REQUEST", "이미 대기 중인 요청이 있습니다.", 409) from error
    text = messages.join_request_arrived(user.nickname, post.title, message)
    return join_request, notification_services.deliver(log, text)


def create_join_proposal(user, post_id, invitee_id, message):
    post = _get_post(post_id)
    if post.author_id != user.pk:
        raise ApiError("FORBIDDEN", "작성자만 제안할 수 있습니다.", 403)
    if invitee_id == user.pk:
        raise ApiError("OWN_POST", "나에게는 제안할 수 없습니다.", 400)
    _check_open(post)
    invitee = User.objects.filter(pk=invitee_id).first()
    if invitee is None:
        raise ApiError("NOT_FOUND", "교육생이 없습니다.", 404)
    _check_not_member(post.pk, invitee.pk)
    try:
        with transaction.atomic():
            join_proposal = JoinProposal.objects.create(
                post=post, invitee=invitee, message=message, status=MatchStatus.PENDING
            )
            log = notification_services.open_log(Kind.JOIN_PROPOSAL, invitee, join_proposal=join_proposal)
    except IntegrityError as error:
        if "join_proposals_pending_uniq" not in str(error):
            raise
        raise ApiError("DUPLICATE_PROPOSAL", "이미 대기 중인 제안이 있습니다.", 409) from error
    text = messages.join_proposal_arrived(user.nickname, post.title, message)
    return join_proposal, notification_services.deliver(log, text)


def change_join_request(user, request_id, status):
    join_request = selectors.get_join_request(request_id)
    if join_request is None:
        raise ApiError("NOT_FOUND", "참여 요청이 없습니다.", 404)
    applicant, author = join_request.applicant, join_request.post.author
    _check_role(user, status, answerer=author, sender=applicant)
    with transaction.atomic():
        _settle(join_request, applicant.pk, status, "이미 처리된 요청입니다.")
        if status == MatchStatus.CANCELED:
            return join_request, None
        log = notification_services.open_log(Kind.REQUEST_RESPONSE, applicant, join_request=join_request)
    text = messages.join_request_answered(user.nickname, join_request.post.title, status == MatchStatus.ACCEPTED)
    return join_request, notification_services.deliver(log, text)


def change_join_proposal(user, proposal_id, status):
    join_proposal = selectors.get_join_proposal(proposal_id)
    if join_proposal is None:
        raise ApiError("NOT_FOUND", "합류 제안이 없습니다.", 404)
    invitee, author = join_proposal.invitee, join_proposal.post.author
    _check_role(user, status, answerer=invitee, sender=author)
    with transaction.atomic():
        _settle(join_proposal, invitee.pk, status, "이미 처리된 제안입니다.")
        if status == MatchStatus.CANCELED:
            return join_proposal, None
        log = notification_services.open_log(Kind.PROPOSAL_RESPONSE, author, join_proposal=join_proposal)
    text = messages.join_proposal_answered(user.nickname, join_proposal.post.title, status == MatchStatus.ACCEPTED)
    return join_proposal, notification_services.deliver(log, text)


def _get_post(post_id):
    post = selectors.get_post(post_id)
    if post is None:
        raise ApiError("NOT_FOUND", "모집글이 없습니다.", 404)
    return post


def _check_open(post):
    if post.deleted_at is not None or post.status != RecruitmentPost.Status.OPEN:
        raise ApiError("POST_CLOSED", "마감된 모집글입니다.", 409)


def _check_not_member(post_id, user_id):
    if selectors.is_member(post_id, user_id):
        raise ApiError("ALREADY_MEMBER", "이미 팀원입니다.", 409)


def _check_role(user, status, *, answerer, sender):
    allowed = sender if status == MatchStatus.CANCELED else answerer
    if user.pk != allowed.pk:
        raise ApiError("FORBIDDEN", "이 상태로 바꿀 권한이 없습니다.", 403)


def _settle(match, member_id, status, settled_message):
    accepting = status == MatchStatus.ACCEPTED
    already_settled = ApiError("ALREADY_RESPONDED", settled_message, 409)
    if accepting:
        post = RecruitmentPost.all_objects.select_for_update(no_key=True).get(pk=match.post_id)
        match.refresh_from_db(fields=["status"])
        if match.status != MatchStatus.PENDING:
            raise already_settled
        _check_open(post)
        _check_not_member(post.pk, member_id)
        if selectors.count_accepted(post.pk) >= post.headcount:
            raise ApiError("POST_FULL", "모집 인원이 가득 찼습니다.", 409)
        match.post = post
    now = timezone.now()
    responded_at = None if status == MatchStatus.CANCELED else now
    changed = (
        type(match)
        .objects.filter(pk=match.pk, status=MatchStatus.PENDING)
        .update(status=status, responded_at=responded_at, updated_at=now)
    )
    if changed == 0:
        raise already_settled
    match.status = status
    match.responded_at = responded_at
    if accepting:
        RecruitmentPost.all_objects.filter(pk=match.post_id).update(updated_at=now)
