from django.conf import settings
from django.db import models

from common.models import CreatedModel, UpdatedModel, UUIDModel


class MatchStatus(models.TextChoices):
    PENDING = "PENDING"
    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"
    CANCELED = "CANCELED"


class JoinRequest(UUIDModel, CreatedModel, UpdatedModel):
    post = models.ForeignKey("recruitment.RecruitmentPost", models.PROTECT, related_name="join_requests")
    applicant = models.ForeignKey(settings.AUTH_USER_MODEL, models.PROTECT, related_name="join_requests")
    message = models.TextField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=MatchStatus.choices)
    responded_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "join_requests"
        constraints = [
            models.UniqueConstraint(
                fields=["post", "applicant"],
                condition=models.Q(status=MatchStatus.PENDING),
                name="join_requests_pending_uniq",
            ),
        ]


class JoinProposal(UUIDModel, CreatedModel, UpdatedModel):
    post = models.ForeignKey("recruitment.RecruitmentPost", models.PROTECT, related_name="join_proposals")
    invitee = models.ForeignKey(settings.AUTH_USER_MODEL, models.PROTECT, related_name="join_proposals")
    message = models.TextField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=MatchStatus.choices)
    responded_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "join_proposals"
        constraints = [
            models.UniqueConstraint(
                fields=["post", "invitee"],
                condition=models.Q(status=MatchStatus.PENDING),
                name="join_proposals_pending_uniq",
            ),
        ]
