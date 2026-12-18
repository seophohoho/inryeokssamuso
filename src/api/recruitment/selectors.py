from django.utils import timezone

from profiles import student_selectors
from recruitment import search
from recruitment.models import RecruitmentPost

WITHDRAWN_NICKNAME = "탈퇴한 사용자"


def search_posts(**params):
    return search.search_posts(**params)


def list_choices():
    return {"post_roles": search.list_post_roles(), **student_selectors.list_student_choices()}


def get_post_detail(post_id):
    post = RecruitmentPost.objects.select_related("author", "contest").filter(pk=post_id).first()
    if post is None:
        return None
    links = post.post_technologies.select_related("technology").order_by("technology__name")
    return {
        "id": str(post.pk),
        "kind": post.kind,
        "title": post.title,
        "description": post.description,
        "status": post.status,
        "roles": post.roles,
        "technologies": [{"id": str(link.technology_id), "name": link.technology.name} for link in links],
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


def _contest(contest):
    if contest is None:
        return None
    return {"id": str(contest.pk), "source_title": contest.source_title, "source_url": contest.source_url}


def _contact(user):
    withdrawn = user.deleted_at is not None
    return {
        "user_id": str(user.pk),
        "nickname": WITHDRAWN_NICKNAME if withdrawn else user.nickname,
        "mattermost_username": None if withdrawn else user.mattermost_username,
    }


def _iso(value):
    return timezone.localtime(value).isoformat() if value else None
