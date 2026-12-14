from django.conf import settings
from django.db import models

from common.models import UUIDModel


class ClientMode(models.TextChoices):
    WEB = "WEB"
    METAVERSE = "METAVERSE"


class Event(UUIDModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, models.PROTECT, related_name="%(class)s_set")
    occurred_at = models.DateTimeField()

    class Meta:
        abstract = True


class SearchEvent(Event):
    class TargetKind(models.TextChoices):
        STUDENT = "STUDENT"
        POST = "POST"
        CONTEST = "CONTEST"

    mode = models.CharField(max_length=20, choices=ClientMode.choices)
    target_kind = models.CharField(max_length=20, choices=TargetKind.choices)
    keyword = models.TextField(null=True, blank=True)
    filters = models.JSONField()
    result_count = models.IntegerField()

    class Meta:
        db_table = "search_events"


class ProfileViewEvent(Event):
    mode = models.CharField(max_length=20, choices=ClientMode.choices)
    target_user = models.ForeignKey(settings.AUTH_USER_MODEL, models.PROTECT, related_name="profile_views_received")

    class Meta:
        db_table = "profile_view_events"


class PostViewEvent(Event):
    mode = models.CharField(max_length=20, choices=ClientMode.choices)
    post = models.ForeignKey("recruitment.RecruitmentPost", models.PROTECT, related_name="view_events")

    class Meta:
        db_table = "post_view_events"


class ContestViewEvent(Event):
    mode = models.CharField(max_length=20, choices=ClientMode.choices)
    contest = models.ForeignKey("contests.Contest", models.PROTECT, related_name="view_events")

    class Meta:
        db_table = "contest_view_events"


class ModeSwitchEvent(Event):
    from_mode = models.CharField(max_length=20, choices=ClientMode.choices)
    to_mode = models.CharField(max_length=20, choices=ClientMode.choices)

    class Meta:
        db_table = "mode_switch_events"


class FacilityInteractionEvent(Event):
    facility_key = models.CharField(max_length=50)

    class Meta:
        db_table = "facility_interaction_events"
