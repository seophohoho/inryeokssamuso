from datetime import timedelta
from math import ceil

from django.db import transaction
from django.db.models import F
from django.utils import timezone
from rest_framework.exceptions import NotAuthenticated, ValidationError

from accounts import selectors as account_selectors
from accounts.models import User
from common.exceptions import ApiError
from github_data import services as github_services
from profiles import photos, selectors
from profiles.choices import GITHUB_CONNECT, GITHUB_DISCONNECT
from profiles.models import PopularityVote, Profile, ProfileProject, ProfileTechnology
from technologies import selectors as technology_selectors

AFFILIATION_FIELDS = ("campus", "cohort", "class_no")
PROFILE_FIELDS = (*AFFILIATION_FIELDS, "introduction", "participation_status", "desired_roles", "interest_domains")
ONBOARDING_FIELDS = (*AFFILIATION_FIELDS, "desired_roles", "interest_domains")
PROJECT_FIELDS = ("title", "description", "role", "url", "started_on", "ended_on")
VOTE_COOLDOWN = timedelta(minutes=30)


def create_for_signup(user, affiliation, photo_key=None):
    values = {field: affiliation.get(field) for field in AFFILIATION_FIELDS}
    profile, _ = Profile.objects.update_or_create(
        user=user,
        defaults=values,
        create_defaults={**values, "participation_status": Profile.ParticipationStatus.SEEKING},
    )
    _replace_photo(profile, photo_key)


def save_profile(user, data):
    _check_technologies(data["technology_ids"])
    values = {field: data.get(field) for field in PROFILE_FIELDS}
    with photos.stored(data.get("photo")) as photo_key, transaction.atomic():
        profile, _ = Profile.objects.update_or_create(
            user_id=user.pk,
            defaults=values,
            create_defaults={**values, "onboarded_at": timezone.now()},
        )
        if account_selectors.get_active_user(user.pk) is None:
            raise NotAuthenticated
        if "photo" in data:
            _replace_photo(profile, photo_key)
        _replace_technologies(profile, data["technology_ids"])
        _apply_github(user, data)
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


def remove_photo(user_id):
    profile = Profile.objects.select_for_update(no_key=True).filter(user_id=user_id).first()
    if profile is not None:
        _replace_photo(profile, None)


def mark_updated(user_id, at):
    Profile.objects.filter(user_id=user_id).update(updated_at=at)


def add_study_minutes(user_id, minutes):
    Profile.objects.filter(user_id=user_id).update(study_minutes=F("study_minutes") + minutes)


def vote_popularity(voter_id, target_id, value):
    if voter_id == target_id:
        raise ApiError("SELF_VOTE", "자신의 인기도는 바꿀 수 없습니다.", 400)
    with transaction.atomic():
        voter = User.objects.select_for_update(no_key=True).filter(pk=voter_id).first()
        if voter is None or account_selectors.get_active_user(target_id) is None:
            raise ApiError("NOT_FOUND", "사용자가 없습니다.", 404)
        now = timezone.now()
        last = selectors.get_last_vote(voter_id)
        left = last.created_at + VOTE_COOLDOWN - now if last else timedelta(0)
        if left > timedelta(0):
            minutes = ceil(left / timedelta(minutes=1))
            raise ApiError("VOTE_COOLDOWN", f"{minutes}분 뒤에 다시 할 수 있습니다.", 409)
        PopularityVote.objects.create(voter_id=voter_id, target_id=target_id, value=value, created_at=now)
        return {"popularity": selectors.get_popularity(target_id)}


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
    check_onboarding(user, data)
    with transaction.atomic():
        apply_onboarding(user, data)
    return selectors.get_profile_detail(user.pk)


def check_onboarding(user, data):
    _get_profile(user.pk)
    technology_ids = data.get("technology_ids")
    if technology_ids is not None and technology_selectors.count_existing(technology_ids) != len(technology_ids):
        raise ApiError("VALIDATION_ERROR", "존재하지 않는 기술이 있습니다.", 400)


def apply_onboarding(user, data):
    technology_ids = data.get("technology_ids")
    profile = _lock_profile(user.pk)
    fields = [field for field in ONBOARDING_FIELDS if field in data]
    for field in fields:
        setattr(profile, field, data[field])
    if profile.onboarded_at is None:
        profile.onboarded_at = timezone.now()
        fields.append("onboarded_at")
    connects_github = data.get("github") == GITHUB_CONNECT
    if fields or technology_ids is not None or connects_github:
        profile.save(update_fields=[*fields, "updated_at"])
    if technology_ids is not None:
        _replace_technologies(profile, technology_ids)
    if connects_github:
        github_services.confirm_authorization(user)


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


def _apply_github(user, data):
    if data.get("github") == GITHUB_CONNECT:
        github_services.confirm_authorization(user)
    elif data.get("github") == GITHUB_DISCONNECT:
        github_services.unlink(user)


def _replace_photo(profile, photo_key):
    previous = profile.photo_key
    if previous == photo_key:
        return
    profile.photo_key = photo_key
    profile.save(update_fields=["photo_key"])
    if previous is not None:
        transaction.on_commit(lambda: photos.discard(previous))


def _replace_technologies(profile, technology_ids):
    ProfileTechnology.objects.filter(profile=profile).delete()
    ProfileTechnology.objects.bulk_create(
        [ProfileTechnology(profile=profile, technology_id=technology_id) for technology_id in technology_ids]
    )
