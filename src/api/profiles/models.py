from django.conf import settings
from django.contrib.postgres.fields import ArrayField
from django.db import models
from django.db.models import F, Q

from common.models import CreatedModel, SoftDeleteModel, UpdatedModel, UUIDModel


class Profile(UUIDModel, CreatedModel, UpdatedModel):
    class ParticipationStatus(models.TextChoices):
        SEEKING = "SEEKING"
        IN_TEAM = "IN_TEAM"
        NOT_SEEKING = "NOT_SEEKING"

    user = models.OneToOneField(settings.AUTH_USER_MODEL, models.PROTECT, related_name="profile")
    introduction = models.TextField(null=True, blank=True)
    participation_status = models.CharField(max_length=20, choices=ParticipationStatus.choices)
    campus = models.CharField(max_length=20, null=True, blank=True)
    cohort = models.PositiveSmallIntegerField(null=True, blank=True)
    class_no = models.PositiveSmallIntegerField(null=True, blank=True)
    onboarded_at = models.DateTimeField(null=True, blank=True)
    desired_roles = ArrayField(models.TextField(), default=list, blank=True)
    interest_domains = ArrayField(models.TextField(), default=list, blank=True)
    photo_key = models.UUIDField(unique=True, null=True, blank=True)
    study_minutes = models.PositiveIntegerField(db_default=0)

    class Meta:
        db_table = "profiles"


class ProfileProject(UUIDModel, CreatedModel, UpdatedModel, SoftDeleteModel):
    profile = models.ForeignKey(Profile, models.PROTECT, related_name="projects")
    title = models.CharField(max_length=100)
    description = models.TextField()
    role = models.CharField(max_length=50, null=True, blank=True)
    url = models.TextField(null=True, blank=True)
    started_on = models.DateField(null=True, blank=True)
    ended_on = models.DateField(null=True, blank=True)

    class Meta:
        db_table = "profile_projects"


class ProfileTechnology(UUIDModel):
    profile = models.ForeignKey(Profile, models.PROTECT, related_name="profile_technologies")
    technology = models.ForeignKey("technologies.Technology", models.PROTECT, related_name="profile_technologies")

    class Meta:
        db_table = "profile_technologies"
        constraints = [
            models.UniqueConstraint(fields=["profile", "technology"], name="profile_technologies_uniq"),
        ]


class PopularityVote(UUIDModel, CreatedModel):
    voter = models.ForeignKey(
        settings.AUTH_USER_MODEL, models.PROTECT, related_name="given_popularity_votes", db_index=False
    )
    target = models.ForeignKey(settings.AUTH_USER_MODEL, models.PROTECT, related_name="received_popularity_votes")
    value = models.SmallIntegerField()

    class Meta:
        db_table = "popularity_votes"
        constraints = [
            models.CheckConstraint(condition=Q(value__in=[1, -1]), name="popularity_votes_value_check"),
            models.CheckConstraint(condition=~Q(voter=F("target")), name="popularity_votes_self_check"),
        ]
        indexes = [models.Index(fields=["voter", "-created_at"], name="popularity_votes_voter_idx")]
