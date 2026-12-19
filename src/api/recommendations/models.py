from django.conf import settings
from django.db import models

from common.models import CreatedModel, UUIDModel


class RecommendationRequest(UUIDModel, CreatedModel):
    class Kind(models.TextChoices):
        TEAMMATE = "TEAMMATE"
        TEAM = "TEAM"
        CONTEST = "CONTEST"

    class Status(models.TextChoices):
        SUCCEEDED = "SUCCEEDED"
        FAILED = "FAILED"

    requester = models.ForeignKey(settings.AUTH_USER_MODEL, models.PROTECT, related_name="recommendation_requests")
    kind = models.CharField(max_length=20, choices=Kind.choices)
    post = models.ForeignKey(
        "recruitment.RecruitmentPost",
        models.PROTECT,
        null=True,
        blank=True,
        related_name="recommendation_requests",
    )
    agent_message = models.ForeignKey(
        "agent.AgentMessage", models.PROTECT, null=True, blank=True, related_name="recommendation_requests"
    )
    conditions = models.JSONField()
    model_name = models.CharField(max_length=100)
    status = models.CharField(max_length=20, choices=Status.choices)

    class Meta:
        db_table = "recommendation_requests"


class RecommendationItem(UUIDModel, CreatedModel):
    request = models.ForeignKey(RecommendationRequest, models.PROTECT, related_name="items")
    rank = models.SmallIntegerField()
    match_type = models.CharField(max_length=10, null=True, blank=True)
    score = models.FloatField()
    reason = models.TextField()
    evidence = models.JSONField()
    target_user = models.ForeignKey(
        settings.AUTH_USER_MODEL, models.PROTECT, null=True, blank=True, related_name="recommended_in"
    )
    target_post = models.ForeignKey(
        "recruitment.RecruitmentPost", models.PROTECT, null=True, blank=True, related_name="recommended_in"
    )
    target_contest = models.ForeignKey(
        "contests.Contest", models.PROTECT, null=True, blank=True, related_name="recommended_in"
    )

    class Meta:
        db_table = "recommendation_items"
        constraints = [
            models.UniqueConstraint(fields=["request", "rank"], name="recommendation_items_rank_uniq"),
        ]
