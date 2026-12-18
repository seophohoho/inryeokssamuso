from django.contrib.postgres.fields import ArrayField
from django.db import models

from common.models import CreatedModel, SoftDeleteModel, UpdatedModel, UUIDModel


class ContestRawItem(UUIDModel):
    provider = models.CharField(max_length=30)
    external_key = models.TextField()
    payload = models.JSONField()
    collected_at = models.DateTimeField()
    collection_run = models.ForeignKey(
        "collection.CollectionRun", models.PROTECT, null=True, blank=True, related_name="contest_raw_items"
    )

    class Meta:
        db_table = "contest_raw_items"
        constraints = [
            models.UniqueConstraint(fields=["provider", "external_key"], name="contest_raw_items_uniq"),
        ]


class Contest(UUIDModel, CreatedModel, UpdatedModel, SoftDeleteModel):
    class Kind(models.TextChoices):
        CONTEST = "CONTEST"
        HACKATHON = "HACKATHON"
        EVENT = "EVENT"
        OTHER = "OTHER"

    raw_item = models.OneToOneField(ContestRawItem, models.PROTECT, related_name="contest")
    source_title = models.TextField()
    source_url = models.TextField()
    source_category = models.CharField(max_length=100, null=True, blank=True)
    source_description = models.TextField(null=True, blank=True)
    source_published_at = models.DateTimeField(null=True, blank=True)
    kind = models.CharField(max_length=20, choices=Kind.choices, null=True, blank=True)
    is_dev_related = models.BooleanField(null=True, blank=True)
    summary = models.TextField(null=True, blank=True)
    organizer = models.TextField(null=True, blank=True)
    apply_starts_on = models.DateField(null=True, blank=True)
    apply_ends_on = models.DateField(null=True, blank=True)
    eligibility = ArrayField(models.TextField(), default=list, blank=True)
    field_raw = models.TextField(null=True, blank=True)
    field = ArrayField(models.TextField(), default=list, blank=True)
    region_raw = models.TextField(null=True, blank=True)
    region = models.TextField(null=True, blank=True)
    activity_period = models.TextField(null=True, blank=True)
    prize = models.TextField(null=True, blank=True)
    processed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "contests"


class ContestTechnology(UUIDModel):
    contest = models.ForeignKey(Contest, models.PROTECT, related_name="contest_technologies")
    technology = models.ForeignKey("technologies.Technology", models.PROTECT, related_name="contest_technologies")

    class Meta:
        db_table = "contest_technologies"
        verbose_name_plural = "contest technologies"
        constraints = [
            models.UniqueConstraint(fields=["contest", "technology"], name="contest_technologies_uniq"),
        ]
