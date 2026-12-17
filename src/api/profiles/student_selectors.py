from datetime import timedelta

from django.db.models import F, Sum
from django.utils import timezone

from accounts import selectors as account_selectors
from github_data.models import GithubAccount
from profiles import selectors, student_search

CONTRIBUTION_DAYS = 365
PROFILE_FIELDS = (
    "introduction",
    "participation_status",
    "desired_roles",
    "interest_domains",
    "technologies",
    "projects",
)


def search_students(**params):
    return student_search.search_students(**params)


def get_student_detail(user_id):
    user = account_selectors.get_active_user(user_id)
    if user is None:
        return None
    profile = selectors.get_profile_detail(user.pk)
    if profile is None:
        return None
    return {
        "user_id": str(user.pk),
        "nickname": user.nickname,
        "mattermost_username": user.mattermost_username,
        **{field: profile[field] for field in PROFILE_FIELDS},
        "github": _github_summary(user.pk),
    }


def _github_summary(user_id):
    account = GithubAccount.objects.filter(user_id=user_id).first()
    if account is None:
        return None
    since = timezone.localdate() - timedelta(days=CONTRIBUTION_DAYS)
    contributions = account.daily_contributions.filter(contributed_on__gt=since).aggregate(
        total=Sum("contribution_count")
    )
    repositories = account.repositories.filter(is_fork=False, is_archived=False).order_by(
        F("pushed_at").desc(nulls_last=True), "name"
    )
    return {
        "login": account.login,
        "last_synced_at": _to_iso(account.last_synced_at),
        "total_contributions": contributions["total"] or 0,
        "repositories": [
            {
                "name": repository.name,
                "description": repository.description,
                "primary_language": repository.primary_language,
                "topics": repository.topics,
                "html_url": repository.html_url,
                "pushed_at": _to_iso(repository.pushed_at),
            }
            for repository in repositories
        ],
    }


def _to_iso(value):
    return timezone.localtime(value).isoformat() if value else None
