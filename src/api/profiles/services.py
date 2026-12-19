from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from common.exceptions import ApiError
from github_data import github
from github_data import selectors as github_selectors
from github_data import services as github_services
from profiles import selectors
from profiles.models import Profile, ProfileProject, ProfileTechnology
from technologies import selectors as technology_selectors

AFFILIATION_FIELDS = ("campus", "cohort", "class_no")
PROFILE_FIELDS = (*AFFILIATION_FIELDS, "introduction", "participation_status", "desired_roles", "interest_domains")
ONBOARDING_FIELDS = (*AFFILIATION_FIELDS, "desired_roles", "interest_domains")
PROJECT_FIELDS = ("title", "description", "role", "url", "started_on", "ended_on")


def create_for_signup(user, affiliation):
    values = {field: affiliation.get(field) for field in AFFILIATION_FIELDS}
    Profile.objects.update_or_create(
        user=user,
        defaults=values,
        create_defaults={**values, "participation_status": Profile.ParticipationStatus.SEEKING},
    )


def save_profile(user, data):
    _check_technologies(data["technology_ids"])
    github_user = _lookup_changed_github(user, data)
    values = {field: data.get(field) for field in PROFILE_FIELDS}
    with transaction.atomic():
        profile, _ = Profile.objects.update_or_create(
            user_id=user.pk,
            defaults=values,
            create_defaults={**values, "onboarded_at": timezone.now()},
        )
        _replace_technologies(profile, data["technology_ids"])
        _apply_github(user, data, github_user)
    return selectors.get_profile_detail(user.pk)


def update_profile(user_id, changes):
    technology_ids = changes.get("technology_ids")
    if technology_ids is not None:
        _check_technologies(technology_ids)
    with transaction.atomic():
        profile = _lock_profile(user_id)
        fields = [field for field in PROFILE_FIELDS if field in changes]
        for field in fields:
            setattr(profile, field, changes[field])
        profile.save(update_fields=[*fields, "updated_at"])
        if technology_ids is not None:
            _replace_technologies(profile, technology_ids)
    return selectors.get_profile_detail(user_id)


def mark_updated(user_id, at):
    Profile.objects.filter(user_id=user_id).update(updated_at=at)


def add_project(user_id, data):
    with transaction.atomic():
        profile = _lock_profile(user_id)
        project = ProfileProject.objects.create(
            profile=profile, **{field: data.get(field) for field in PROJECT_FIELDS}
        )
        profile.save(update_fields=["updated_at"])
    return project


def replace_project(user_id, project_id, data):
    with transaction.atomic():
        profile = _lock_profile(user_id)
        project = _get_project(profile, project_id)
        for field in PROJECT_FIELDS:
            setattr(project, field, data.get(field))
        project.save(update_fields=PROJECT_FIELDS)
        profile.save(update_fields=["updated_at"])
    return project


def remove_project(user_id, project_id):
    with transaction.atomic():
        profile = _lock_profile(user_id)
        _get_project(profile, project_id).delete()
        profile.save(update_fields=["updated_at"])


def complete_onboarding(user, data):
    github_user = prepare_onboarding(user, data)
    with transaction.atomic():
        apply_onboarding(user, data, github_user)
    return selectors.get_profile_detail(user.pk)


def prepare_onboarding(user, data):
    _get_profile(user.pk)
    technology_ids = data.get("technology_ids")
    if technology_ids is not None and technology_selectors.count_existing(technology_ids) != len(technology_ids):
        raise ApiError("VALIDATION_ERROR", "존재하지 않는 기술이 있습니다.", 400)
    return _lookup_github(data.get("github_login"))


def apply_onboarding(user, data, github_user):
    technology_ids = data.get("technology_ids")
    profile = _lock_profile(user.pk)
    fields = [field for field in ONBOARDING_FIELDS if field in data]
    for field in fields:
        setattr(profile, field, data[field])
    if profile.onboarded_at is None:
        profile.onboarded_at = timezone.now()
        fields.append("onboarded_at")
    if fields or technology_ids is not None or github_user is not None:
        profile.save(update_fields=[*fields, "updated_at"])
    if technology_ids is not None:
        _replace_technologies(profile, technology_ids)
    if github_user is not None:
        github_services.link_account(user, github_user)


def _get_profile(user_id):
    profile = selectors.get_profile_by_user_id(user_id)
    if profile is None:
        raise ApiError("NOT_FOUND", "프로필이 없습니다.", 404)
    return profile


def _lock_profile(user_id):
    profile = Profile.objects.select_for_update(no_key=True).filter(user_id=user_id).first()
    if profile is None:
        raise ApiError("NOT_FOUND", "프로필이 없습니다.", 404)
    return profile


def _get_project(profile, project_id):
    project = selectors.get_project(profile, project_id)
    if project is None:
        raise ApiError("NOT_FOUND", "프로젝트가 없습니다.", 404)
    return project


def _check_technologies(technology_ids):
    if technology_selectors.count_existing(technology_ids) != len(technology_ids):
        raise ValidationError({"technology_ids": ["없는 기술입니다."]})


def _lookup_github(login):
    if not login:
        return None
    try:
        return github.fetch_user(login)
    except github.GithubUserNotFound as error:
        raise ApiError("GITHUB_USER_NOT_FOUND", "GitHub에서 찾을 수 없는 아이디입니다.", 400) from error
    except github.GithubUnavailable as error:
        raise ApiError("GITHUB_UNAVAILABLE", "GitHub 확인에 실패했습니다. 잠시 뒤 다시 시도해 주세요.", 503) from error


def _lookup_changed_github(user, data):
    login = data.get("github_login")
    linked = github_selectors.get_linked_login(user.pk)
    if not login or (linked is not None and linked.lower() == login.lower()):
        return None
    return _lookup_github(login)


def _apply_github(user, data, github_user):
    if "github_login" not in data:
        return
    if data["github_login"] is None:
        github_services.unlink(user)
    elif github_user is not None:
        github_services.link_account(user, github_user)


def _replace_technologies(profile, technology_ids):
    ProfileTechnology.objects.filter(profile=profile).delete()
    ProfileTechnology.objects.bulk_create(
        [ProfileTechnology(profile=profile, technology_id=technology_id) for technology_id in technology_ids]
    )
