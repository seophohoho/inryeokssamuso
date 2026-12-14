from django.db import models

from common.models import UUIDModel


class CollectionRun(UUIDModel):
    class Source(models.TextChoices):
        CONTEST_RSS = "CONTEST_RSS"
        GITHUB = "GITHUB"

    class Status(models.TextChoices):
        RUNNING = "RUNNING"
        SUCCEEDED = "SUCCEEDED"
        FAILED = "FAILED"

    source = models.CharField(max_length=20, choices=Source.choices)
    github_account = models.ForeignKey(
        "github_data.GithubAccount", models.PROTECT, null=True, blank=True, related_name="collection_runs"
    )
    status = models.CharField(max_length=20, choices=Status.choices)
    started_at = models.DateTimeField()
    finished_at = models.DateTimeField(null=True, blank=True)
    fetched_count = models.IntegerField()
    saved_count = models.IntegerField()
    failed_count = models.IntegerField()
    error_message = models.TextField(null=True, blank=True)

    class Meta:
        db_table = "collection_runs"
