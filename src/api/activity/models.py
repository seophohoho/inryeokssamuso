from django.conf import settings
from django.db import models

from common.models import UUIDModel


class ClientMode(models.TextChoices):
    WEB = "WEB"
    METAVERSE = "METAVERSE"


class ActivityEvent(UUIDModel):
    class Kind(models.TextChoices):
        LOGIN = "LOGIN"
        CONTEST_VIEW = "CONTEST_VIEW"
        POST_VIEW = "POST_VIEW"
        STUDENT_VIEW = "STUDENT_VIEW"
        CONTEST_SEARCH = "CONTEST_SEARCH"
        POST_SEARCH = "POST_SEARCH"
        STUDENT_SEARCH = "STUDENT_SEARCH"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, models.PROTECT, related_name="activity_events")
    kind = models.CharField(max_length=20, choices=Kind.choices)
    mode = models.CharField(max_length=20, choices=ClientMode.choices)
    occurred_at = models.DateTimeField()
    target_id = models.UUIDField(null=True, blank=True)
    keyword = models.CharField(max_length=100, null=True, blank=True)
    result_count = models.IntegerField(null=True, blank=True)

    class Meta:
        db_table = "activity_events"
        indexes = [models.Index(fields=["kind", "occurred_at"], name="activity_events_kind_time_idx")]
