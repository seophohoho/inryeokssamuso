from django.db.models import Exists, OuterRef, Prefetch, Q
from django.utils import timezone

from common import selectors as common_selectors
from profiles import student_selectors
from recruitment.models import RecruitmentPost, RecruitmentPostTechnology
from technologies import selectors as technology_selectors

WITHDRAWN_NICKNAME = "탈퇴한 사용자"
CHOICE_LIMIT = 100
LATEST = ("-created_at", "id")
OLDEST = ("created_at", "id")
ORDERS = {"latest": LATEST, "oldest": OLDEST, "relevance": LATEST}


def search_posts(
    *,
    keyword=None,
    technology_ids=None,
    role=None,
    status=RecruitmentPost.Status.OPEN.value,
    contest_id=None,
    sort="latest",
    page=1,
    size=20,
):
    posts = RecruitmentPost.objects.filter(status=status)
    if role:
        posts = posts.filter(roles__contains=[role])
    if technology_ids:
        wanted = RecruitmentPostTechnology.objects.filter(post=OuterRef("pk"), technology_id__in=technology_ids)
        posts = posts.filter(Exists(wanted))
    if contest_id:
        posts = posts.filter(contest_id=contest_id)
    words = (keyword or "").split()
    if words:
        matched = Q()
        for word in words:
            matched |= Q(title__icontains=word) | Q(description__icontains=word)
        posts = posts.filter(matched)
    total = posts.count()
    start = (page - 1) * size
    found = (
        posts.select_related("author", "contest")
        .prefetch_related(Prefetch("post_technologies", queryset=_named_links()))
        .order_by(*ORDERS[sort])[start : start + size]
    )
    return [_summary(post) for post in found], total


def list_choices():
    post_roles = common_selectors.list_most_used(RecruitmentPost.objects.all(), "roles", CHOICE_LIMIT)
    return {"post_roles": post_roles, **student_selectors.list_student_choices()}


def get_post_detail(post_id):
    post = RecruitmentPost.objects.select_related("author", "contest").filter(pk=post_id).first()
    if post is None:
        return None
    return {
        "id": str(post.pk),
        "kind": post.kind,
        "title": post.title,
        "description": post.description,
        "status": post.status,
        "roles": post.roles,
        "technologies": _technologies(_named_links().filter(post=post)),
        "author": _contact(post.author),
        "contest": _contest(post.contest),
        "external_url": post.external_url,
        "closed_at": _iso(post.closed_at),
        "created_at": _iso(post.created_at),
        "updated_at": _iso(post.updated_at),
    }


def list_my_posts(author_id, status=None, page=1, size=20):
    posts = RecruitmentPost.objects.filter(author_id=author_id)
    if status:
        posts = posts.filter(status=status)
    start = (page - 1) * size
    rows = posts.order_by("-created_at", "id")[start : start + size]
    items = [
        {
            "id": str(post.pk),
            "title": post.title,
            "status": post.status,
            "created_at": _iso(post.created_at),
        }
        for post in rows
    ]
    return items, posts.count()


def _summary(post):
    contest = post.contest
    return {
        "id": str(post.pk),
        "kind": post.kind,
        "title": post.title,
        "status": post.status,
        "roles": post.roles,
        "technologies": _technologies(post.post_technologies.all()),
        "author": _author(post.author),
        "contest_id": str(contest.pk) if contest else None,
        "contest_title": contest.source_title if contest else None,
        "contest_url": contest.source_url if contest else None,
        "external_url": post.external_url,
        "created_at": _iso(post.created_at),
    }


def _named_links():
    return (
        RecruitmentPostTechnology.objects.select_related("technology")
        .prefetch_related("technology__aliases")
        .order_by("technology__name")
    )


def _technologies(links):
    return [technology_selectors.to_item(link.technology) for link in links]


def _contest(contest):
    if contest is None:
        return None
    return {
        "id": str(contest.pk),
        "source_title": contest.source_title,
        "source_url": contest.source_url,
        "apply_ends_on": contest.apply_ends_on.isoformat() if contest.apply_ends_on else None,
    }


def _author(user):
    return {"user_id": str(user.pk), "nickname": WITHDRAWN_NICKNAME if user.deleted_at else user.shown_nickname}


def _contact(user):
    return {**_author(user), "mattermost_username": None if user.deleted_at else user.mattermost_username}


def _iso(value):
    return timezone.localtime(value).isoformat() if value else None
