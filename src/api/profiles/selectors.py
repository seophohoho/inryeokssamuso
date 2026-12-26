from django.db.models import Sum
from django.utils import timezone

from profiles import photos
from profiles.models import PopularityVote, Profile, ProfileTechnology
from technologies import selectors as technology_selectors


def get_profile_by_user_id(user_id):
    return Profile.objects.filter(user_id=user_id).first()


def exists_photo(photo_key):
    return Profile.objects.filter(photo_key=photo_key, user__deleted_at__isnull=True).exists()


def get_project(profile, project_id):
    return profile.projects.filter(pk=project_id).first()


def named_technologies():
    return (
        ProfileTechnology.objects.select_related("technology")
        .prefetch_related("technology__aliases")
        .order_by("technology__name")
    )


def get_popularity(user_id):
    return PopularityVote.objects.filter(target_id=user_id).aggregate(total=Sum("value", default=0))["total"]


def get_last_vote(voter_id):
    return PopularityVote.objects.filter(voter_id=voter_id).order_by("-created_at").first()


def get_profile_detail(user_id):
    profile = get_profile_by_user_id(user_id)
    if profile is None:
        return None
    technologies = named_technologies().filter(profile=profile)
    projects = profile.projects.order_by("created_at")
    return {
        "user_id": str(profile.user_id),
        "photo_url": photos.url_of(profile.photo_key),
        "introduction": profile.introduction,
        "participation_status": profile.participation_status,
        "campus": profile.campus,
        "cohort": profile.cohort,
        "class_no": profile.class_no,
        "desired_roles": profile.desired_roles,
        "interest_domains": profile.interest_domains,
        "technologies": [technology_selectors.to_item(item.technology) for item in technologies],
        "projects": [project_data(project) for project in projects],
        "study_minutes": profile.study_minutes,
        "popularity": get_popularity(profile.user_id),
        "updated_at": timezone.localtime(profile.updated_at).isoformat(),
    }


def project_data(project):
    return {
        "id": str(project.pk),
        "title": project.title,
        "description": project.description,
        "role": project.role,
        "url": project.url,
        "started_on": project.started_on.isoformat() if project.started_on else None,
        "ended_on": project.ended_on.isoformat() if project.ended_on else None,
    }
