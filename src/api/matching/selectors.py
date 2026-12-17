from matching.models import JoinProposal, JoinRequest, MatchStatus
from recruitment.models import RecruitmentPost


def get_post(post_id):
    return RecruitmentPost.objects.select_related("author").filter(pk=post_id).first()


def is_member(post_id, user_id):
    return (
        JoinRequest.objects.filter(post_id=post_id, applicant_id=user_id, status=MatchStatus.ACCEPTED).exists()
        or JoinProposal.objects.filter(post_id=post_id, invitee_id=user_id, status=MatchStatus.ACCEPTED).exists()
    )


def count_accepted(post_id):
    requests = JoinRequest.objects.filter(post_id=post_id, status=MatchStatus.ACCEPTED).count()
    proposals = JoinProposal.objects.filter(post_id=post_id, status=MatchStatus.ACCEPTED).count()
    return requests + proposals


def get_join_request(request_id):
    return _join_requests().filter(pk=request_id).first()


def get_join_proposal(proposal_id):
    return _join_proposals().filter(pk=proposal_id).first()


def list_join_requests(*, status=None, page, size, **owner):
    return _page(_join_requests().filter(**owner), status, page, size)


def list_join_proposals(*, status=None, page, size, **owner):
    return _page(_join_proposals().filter(**owner), status, page, size)


def _join_requests():
    return JoinRequest.objects.select_related("post__author", "applicant")


def _join_proposals():
    return JoinProposal.objects.select_related("post__author", "invitee")


def _page(queryset, status, page, size):
    if status is not None:
        queryset = queryset.filter(status=status)
    total = queryset.count()
    start = (page - 1) * size
    if start >= total:
        return [], total
    return list(queryset.order_by("-created_at", "-id")[start : start + size]), total
