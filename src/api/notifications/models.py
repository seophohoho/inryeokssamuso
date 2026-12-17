from django.conf import settings
from django.db import models

from common.models import CreatedModel, UUIDModel


class NotificationLog(UUIDModel, CreatedModel):
    class Kind(models.TextChoices):
        JOIN_REQUEST = "JOIN_REQUEST"
        JOIN_PROPOSAL = "JOIN_PROPOSAL"
        REQUEST_RESPONSE = "REQUEST_RESPONSE"
        PROPOSAL_RESPONSE = "PROPOSAL_RESPONSE"
        CONTACT = "CONTACT"

    class Status(models.TextChoices):
        PENDING = "PENDING"
        SENT = "SENT"
        FAILED = "FAILED"

    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, models.PROTECT, related_name="notification_logs")
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL, models.PROTECT, null=True, blank=True, related_name="sent_notification_logs"
    )
    kind = models.CharField(max_length=30, choices=Kind.choices)
    recruitment_post = models.ForeignKey(
        "recruitment.RecruitmentPost", models.PROTECT, null=True, blank=True, related_name="notification_logs"
    )
    join_request = models.ForeignKey(
        "matching.JoinRequest", models.PROTECT, null=True, blank=True, related_name="notification_logs"
    )
    join_proposal = models.ForeignKey(
        "matching.JoinProposal", models.PROTECT, null=True, blank=True, related_name="notification_logs"
    )
    status = models.CharField(max_length=20, choices=Status.choices)
    attempt_count = models.SmallIntegerField()
    error_message = models.TextField(null=True, blank=True)
    sent_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "notification_logs"
        constraints = [
            models.UniqueConstraint(
                fields=["sender", "recruitment_post"],
                condition=models.Q(kind="CONTACT") & ~models.Q(status="FAILED"),
                name="notification_logs_contact_post_uniq",
            ),
            models.UniqueConstraint(
                fields=["sender", "recipient"],
                condition=models.Q(kind="CONTACT", recruitment_post=None) & ~models.Q(status="FAILED"),
                name="notification_logs_contact_student_uniq",
            ),
        ]
