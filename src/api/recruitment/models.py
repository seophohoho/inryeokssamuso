from django.conf import settings
from django.contrib.postgres.fields import ArrayField
from django.db import models

from common.models import CreatedModel, SoftDeleteModel, UpdatedModel, UUIDModel


class RecruitmentPost(UUIDModel, CreatedModel, UpdatedModel, SoftDeleteModel):
    class Status(models.TextChoices):
        OPEN = "OPEN"
        CLOSED = "CLOSED"

    class Kind(models.TextChoices):
        CONTEST = "CONTEST"
        HACKATHON = "HACKATHON"
        PROJECT = "PROJECT"
        OTHER = "OTHER"

    author = models.ForeignKey(settings.AUTH_USER_MODEL, models.PROTECT, related_name="recruitment_posts")
    contest = models.ForeignKey(
        "contests.Contest", models.PROTECT, null=True, blank=True, related_name="recruitment_posts"
    )
    external_url = models.TextField(null=True, blank=True)
    kind = models.CharField(max_length=20, choices=Kind.choices)
    title = models.CharField(max_length=100)
    description = models.TextField()
    roles = ArrayField(models.TextField(), default=list, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices)
    closed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "recruitment_posts"
        indexes = [models.Index(fields=["created_at"], name="recruitment_posts_created_idx")]


class RecruitmentPostTechnology(UUIDModel):
    post = models.ForeignKey(RecruitmentPost, models.PROTECT, related_name="post_technologies")
    technology = models.ForeignKey("technologies.Technology", models.PROTECT, related_name="post_technologies")

    class Meta:
        db_table = "recruitment_post_technologies"
        constraints = [
            models.UniqueConstraint(fields=["post", "technology"], name="recruitment_post_technologies_uniq"),
        ]
