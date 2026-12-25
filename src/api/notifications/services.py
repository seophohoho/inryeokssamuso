import logging

from django.db import DatabaseError, IntegrityError, transaction
from django.utils import timezone

from accounts import selectors as account_selectors
from common.exceptions import ApiError
from notifications import mattermost, messages
from notifications.models import NotificationLog
from profiles import selectors as profile_selectors
from profiles.models import Profile
from recruitment.models import RecruitmentPost

logger = logging.getLogger(__name__)

Kind = NotificationLog.Kind
Status = NotificationLog.Status


def contact_author(user, post_id):
    post = RecruitmentPost.objects.select_related("author").filter(pk=post_id).first()
    if post is None:
        raise ApiError("NOT_FOUND", "모집글이 없습니다.", 404)
    if post.author_id == user.pk:
        raise ApiError("OWN_POST", "내 모집글에는 보낼 수 없습니다.", 400)
    if post.status != RecruitmentPost.Status.OPEN:
        raise ApiError("POST_CLOSED", "마감된 모집글입니다.", 409)
    if post.author.deleted_at is not None:
        raise ApiError("NOT_FOUND", "작성자가 탈퇴했습니다.", 404)
    text = messages.post_contact(user.shown_nickname, user.mattermost_username, post.title)
    receipt = messages.post_receipt(post.author.shown_nickname, post.author.mattermost_username, post.title)
    return _contact(user, post.author, text, receipt, "이 모집글의 작성자에게 이미 보냈습니다.", recruitment_post=post)


def contact_student(user, student_id):
    if student_id == user.pk:
        raise ApiError("OWN_PROFILE", "나에게는 보낼 수 없습니다.", 400)
    student = account_selectors.get_active_user(student_id)
    profile = student and profile_selectors.get_profile_by_user_id(student.pk)
    if profile is None:
        raise ApiError("NOT_FOUND", "교육생이 없습니다.", 404)
    if profile.participation_status != Profile.ParticipationStatus.SEEKING:
        raise ApiError("NOT_SEEKING", "팀 제안을 받지 않는 교육생입니다.", 409)
    text = messages.student_contact(user.shown_nickname, user.mattermost_username)
    receipt = messages.student_receipt(student.shown_nickname, student.mattermost_username)
    return _contact(user, student, text, receipt, "이 교육생에게 이미 보냈습니다.")


def _contact(sender, recipient, text, receipt, repeated, recruitment_post=None):
    try:
        with transaction.atomic():
            log = open_log(Kind.CONTACT, recipient, sender=sender, recruitment_post=recruitment_post)
    except IntegrityError as error:
        if "notification_logs_contact" not in str(error):
            raise
        raise ApiError("ALREADY_CONTACTED", repeated, 409) from error
    if deliver(log, text) != Status.SENT:
        raise ApiError("MATTERMOST_UNAVAILABLE", "Mattermost로 보내지 못했습니다. 잠시 뒤 다시 시도해 주세요.", 503)
    deliver_receipt(log, receipt)
    return log


def open_log(kind, recipient, *, sender=None, recruitment_post=None):
    withdrawn = recipient.deleted_at is not None
    return NotificationLog.objects.create(
        recipient=recipient,
        sender=sender,
        kind=kind,
        recruitment_post=recruitment_post,
        status=Status.FAILED if withdrawn else Status.PENDING,
        attempt_count=0,
        error_message="recipient has withdrawn" if withdrawn else None,
    )


def deliver(log, text):
    if log.status != Status.PENDING:
        return log.status
    log.attempt_count += 1
    try:
        mattermost.send_direct_message(log.recipient.mattermost_username, text)
    except mattermost.MattermostError as error:
        log.status = Status.FAILED
        log.error_message = f"{type(error).__name__}: {error}"
    else:
        log.status = Status.SENT
        log.sent_at = timezone.now()
    log.save(update_fields=["status", "attempt_count", "error_message", "sent_at"])
    return log.status


def deliver_receipt(log, text):
    try:
        mattermost.send_direct_message(log.sender.mattermost_username, text)
    except mattermost.MattermostError as error:
        log.receipt_status = Status.FAILED
        log.receipt_error_message = f"{type(error).__name__}: {error}"
    else:
        log.receipt_status = Status.SENT
    try:
        log.save(update_fields=["receipt_status", "receipt_error_message"])
    except DatabaseError:
        logger.exception("확인 메시지의 결과를 기록하지 못했습니다.")
    return log.receipt_status
