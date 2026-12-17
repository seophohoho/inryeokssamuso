from django.db.models import Count, IntegerField, OuterRef, Subquery
from django.db.models.functions import Coalesce
from django.utils import timezone

from matching.models import JoinProposal, JoinRequest, MatchStatus
from recruitment import search
from recruitment.models import RecruitmentPost

WITHDRAWN_NICKNAME = "탈퇴한 사용자"


def search_posts(**params):
    return search.search_posts(**params)


def count_accepted(post_id):
    accepted = {"post_id": post_id, "status": MatchStatus.ACCEPTED}
    return JoinRequest.objects.filter(**accepted).count() + JoinProposal.objects.filter(**accepted).count()


def get_post_detail(post_id, viewer_id):
    post = RecruitmentPost.objects.select_related("author", "contest").filter(pk=post_id).first()
    if post is None:
        return None
    links = post.post_technologies.select_related("technology").order_by("technology__name")
    joined = _joined_members(post)
    return {
        "id": str(post.pk),
        "title": post.title,
        "description": post.description,
        "status": post.status,
        "headcount": post.headcount,
        "accepted_count": len(joined),
        "roles": post.roles,
        "technologies": [{"id": str(link.technology_id), "name": link.technology.name} for link in links],
        "author": _contact(post.author),
        "contest": {"id": str(post.contest_id), "source_title": post.contest.source_title} if post.contest else None,
        "members": [{**_contact(post.author), "joined_via": "AUTHOR"}, *joined],
        "my_join_request": _latest_match(post.join_requests.filter(applicant_id=viewer_id)),
        "my_join_proposal": _latest_match(post.join_proposals.filter(invitee_id=viewer_id)),
        "closed_at": _iso(post.closed_at),
        "created_at": _iso(post.created_at),
        "updated_at": _iso(post.updated_at),
    }


def list_my_posts(author_id, status=None, page=1, size=20):
    posts = RecruitmentPost.objects.filter(author_id=author_id)
    if status:
        posts = posts.filter(status=status)
    start = (page - 1) * size
    rows = posts.annotate(
        accepted_count=_count_of(JoinRequest, MatchStatus.ACCEPTED) + _count_of(JoinProposal, MatchStatus.ACCEPTED),
        pending_join_request_count=_count_of(JoinRequest, MatchStatus.PENDING),
    ).order_by("-created_at", "id")[start : start + size]
    items = [
        {
            "id": str(post.pk),
            "title": post.title,
            "status": post.status,
            "headcount": post.headcount,
            "accepted_count": post.accepted_count,
            "pending_join_request_count": post.pending_join_request_count,
            "created_at": _iso(post.created_at),
        }
        for post in rows
    ]
    return items, posts.count()


def _count_of(model, status):
    rows = model.objects.filter(post=OuterRef("pk"), status=status).order_by()
    totals = rows.values("post").annotate(total=Count("pk")).values("total")
    return Coalesce(Subquery(totals, output_field=IntegerField()), 0)


def _joined_members(post):
    requests = post.join_requests.filter(status=MatchStatus.ACCEPTED).select_related("applicant")
    proposals = post.join_proposals.filter(status=MatchStatus.ACCEPTED).select_related("invitee")
    joined = [(row, row.applicant, "REQUEST") for row in requests]
    joined += [(row, row.invitee, "PROPOSAL") for row in proposals]
    joined.sort(key=lambda entry: entry[0].responded_at or entry[0].created_at)
    return [{**_contact(user), "joined_via": via} for _, user, via in joined]


def _latest_match(rows):
    row = rows.exclude(status=MatchStatus.CANCELED).order_by("-created_at").first()
    return {"id": str(row.pk), "status": row.status} if row else None


def _contact(user):
    withdrawn = user.deleted_at is not None
    return {
        "user_id": str(user.pk),
        "nickname": WITHDRAWN_NICKNAME if withdrawn else user.nickname,
        "mattermost_username": None if withdrawn else user.mattermost_username,
    }


def _iso(value):
    return timezone.localtime(value).isoformat() if value else None
