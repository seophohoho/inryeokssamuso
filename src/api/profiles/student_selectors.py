from django.db.models import Exists, F, OuterRef, Prefetch, Q
from django.utils import timezone

from accounts import selectors as account_selectors
from accounts.models import NAMELESS_NICKNAME
from common import selectors as common_selectors
from github_data import selectors as github_selectors
from github_data.models import GithubAccount
from profiles import photos, selectors
from profiles.models import Profile, ProfileProject, ProfileTechnology
from technologies import selectors as technology_selectors

PROFILE_FIELDS = (
    "photo_url",
    "introduction",
    "participation_status",
    "campus",
    "cohort",
    "class_no",
    "desired_roles",
    "interest_domains",
    "technologies",
    "projects",
    "popularity",
)
LATEST = ("-updated_at", "user_id")
CHOICE_FIELDS = {"student_roles": "desired_roles", "interest_domains": "interest_domains"}
CHOICE_LIMIT = 100


def search_students(
    *,
    viewer_id,
    keyword=None,
    technology_ids=None,
    participation_status=None,
    desired_role=None,
    interest_domain=None,
    campus=None,
    cohort=None,
    class_no=None,
    sort=None,
    page=1,
    size=20,
):
    exact = {"participation_status": participation_status, "campus": campus, "cohort": cohort, "class_no": class_no}
    profiles = (
        Profile.objects.filter(user__deleted_at__isnull=True)
        .exclude(user_id=viewer_id)
        .filter(**{field: value for field, value in exact.items() if value not in (None, "")})
    )
    if desired_role:
        profiles = profiles.filter(desired_roles__contains=[desired_role])
    if interest_domain:
        profiles = profiles.filter(interest_domains__contains=[interest_domain])
    if technology_ids:
        owned = ProfileTechnology.objects.filter(profile=OuterRef("pk"), technology_id__in=technology_ids)
        profiles = profiles.filter(Exists(owned))
    for word in (keyword or "").split():
        projects = ProfileProject.objects.filter(
            Q(title__icontains=word) | Q(description__icontains=word), profile=OuterRef("pk")
        )
        profiles = profiles.filter(
            Q(user__nickname__icontains=word) | Q(introduction__icontains=word) | Exists(projects)
        )
    total = profiles.count()
    start = (page - 1) * size
    found = (
        profiles.annotate(nickname=F("user__nickname"))
        .prefetch_related(Prefetch("profile_technologies", queryset=selectors.named_technologies()))
        .order_by(*LATEST)[start : start + size]
    )
    return [_summary(profile) for profile in found], total


def list_student_choices():
    profiles = Profile.objects.filter(user__deleted_at__isnull=True)
    return {
        name: common_selectors.list_most_used(profiles, field, CHOICE_LIMIT) for name, field in CHOICE_FIELDS.items()
    }


def get_student_detail(user_id):
    user = account_selectors.get_active_user(user_id)
    if user is None:
        return None
    profile = selectors.get_profile_detail(user.pk)
    if profile is None:
        return None
    return {
        "user_id": str(user.pk),
        "nickname": user.shown_nickname,
        "mattermost_username": user.mattermost_username,
        **{field: profile[field] for field in PROFILE_FIELDS},
        "github": _github_summary(user.pk),
    }


def _summary(profile):
    return {
        "user_id": str(profile.user_id),
        "nickname": profile.nickname or NAMELESS_NICKNAME,
        "photo_url": photos.url_of(profile.photo_key),
        "participation_status": profile.participation_status,
        "campus": profile.campus,
        "cohort": profile.cohort,
        "class_no": profile.class_no,
        "desired_roles": profile.desired_roles,
        "interest_domains": profile.interest_domains,
        "technologies": [technology_selectors.to_item(item.technology) for item in profile.profile_technologies.all()],
    }


def _github_summary(user_id):
    account = GithubAccount.objects.filter(user_id=user_id).first()
    if account is None:
        return None
    repositories = account.repositories.filter(is_fork=False, is_archived=False).order_by(
        F("pushed_at").desc(nulls_last=True), "name"
    )
    return {
        "login": account.login,
        "last_synced_at": _to_iso(account.last_synced_at),
        "total_contributions": github_selectors.sum_contributions(account),
        "contributions": github_selectors.list_contributions(account),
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
