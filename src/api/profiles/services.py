from django.db import transaction
from django.utils import timezone

from common.exceptions import ApiError
from github_data import github
from github_data import services as github_services
from profiles import selectors
from profiles.models import Profile, ProfileTechnology
from technologies import selectors as technology_selectors

AFFILIATION_FIELDS = ("campus", "cohort", "class_no")


def create_for_signup(user, affiliation):
    values = {field: affiliation.get(field) for field in AFFILIATION_FIELDS}
    Profile.objects.update_or_create(
        user=user,
        defaults=values,
        create_defaults={**values, "participation_status": Profile.ParticipationStatus.SEEKING},
    )


def update_affiliation(user_id, changes):
    profile = _get_profile(user_id)
    fields = [field for field in AFFILIATION_FIELDS if field in changes]
    for field in fields:
        setattr(profile, field, changes[field])
    if fields:
        profile.save(update_fields=fields)
    return selectors.get_profile_detail(user_id)


def complete_onboarding(user, data):
    profile = _get_profile(user.pk)
    technology_ids = data.get("technology_ids")
    if technology_ids is not None and technology_selectors.count_existing(technology_ids) != len(technology_ids):
        raise ApiError("VALIDATION_ERROR", "존재하지 않는 기술이 있습니다.", 400)
    github_user = _lookup_github(data.get("github_login"))
    with transaction.atomic():
        fields = [field for field in AFFILIATION_FIELDS if field in data]
        for field in fields:
            setattr(profile, field, data[field])
        if profile.onboarded_at is None:
            profile.onboarded_at = timezone.now()
            fields.append("onboarded_at")
        if fields:
            profile.save(update_fields=fields)
        if technology_ids is not None:
            _replace_technologies(profile, technology_ids)
        if github_user is not None:
            github_services.link_account(user, github_user)
    return selectors.get_profile_detail(user.pk)


def _get_profile(user_id):
    profile = selectors.get_profile_by_user_id(user_id)
    if profile is None:
        raise ApiError("NOT_FOUND", "프로필이 없습니다.", 404)
    return profile


def _lookup_github(login):
    if not login:
        return None
    try:
        return github.fetch_user(login)
    except github.GithubUserNotFound as error:
        raise ApiError("GITHUB_USER_NOT_FOUND", "GitHub에서 찾을 수 없는 아이디입니다.", 400) from error
    except github.GithubUnavailable as error:
        raise ApiError("GITHUB_UNAVAILABLE", "GitHub 확인에 실패했습니다. 잠시 뒤 다시 시도해 주세요.", 503) from error


def _replace_technologies(profile, technology_ids):
    ProfileTechnology.objects.filter(profile=profile).delete()
    ProfileTechnology.objects.bulk_create(
        [ProfileTechnology(profile=profile, technology_id=technology_id) for technology_id in technology_ids]
    )
