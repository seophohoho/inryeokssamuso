from django.conf import settings
from django.contrib.postgres.fields import ArrayField
from django.db import models

from common.models import CreatedModel, SoftDeleteModel, UpdatedModel, UUIDModel


class GithubAccount(UUIDModel, CreatedModel, UpdatedModel, SoftDeleteModel):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, models.PROTECT, related_name="github_account")
    login = models.CharField(max_length=39)
    github_user_id = models.BigIntegerField(null=True, blank=True, unique=True)
    consented_at = models.DateTimeField()
    last_synced_at = models.DateTimeField(null=True, blank=True)
    access_token_encrypted = models.TextField(null=True, blank=True)

    class Meta:
        db_table = "github_accounts"


class GithubAuthorization(UUIDModel, CreatedModel):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, models.PROTECT, related_name="github_authorization")
    github_user_id = models.BigIntegerField()
    login = models.CharField(max_length=39)
    access_token_encrypted = models.TextField()
    expires_at = models.DateTimeField()

    class Meta:
        db_table = "github_authorizations"


class GithubRawItem(UUIDModel):
    class Resource(models.TextChoices):
        USER = "USER"
        REPOSITORY = "REPOSITORY"
        CONTRIBUTION_CALENDAR = "CONTRIBUTION_CALENDAR"

    github_account = models.ForeignKey(GithubAccount, models.PROTECT, related_name="raw_items")
    resource = models.CharField(max_length=30, choices=Resource.choices)
    external_key = models.TextField()
    payload = models.JSONField()
    collected_at = models.DateTimeField()
    collection_run = models.ForeignKey(
        "collection.CollectionRun", models.PROTECT, null=True, blank=True, related_name="github_raw_items"
    )

    class Meta:
        db_table = "github_raw_items"
        constraints = [
            models.UniqueConstraint(
                fields=["github_account", "resource", "external_key"], name="github_raw_items_uniq"
            ),
        ]


class GithubRepository(UUIDModel, CreatedModel, UpdatedModel, SoftDeleteModel):
    github_account = models.ForeignKey(GithubAccount, models.PROTECT, related_name="repositories")
    github_repo_id = models.BigIntegerField()
    name = models.CharField(max_length=100)
    description = models.TextField(null=True, blank=True)
    primary_language = models.CharField(max_length=50, null=True, blank=True)
    topics = ArrayField(models.TextField(), default=list, blank=True)
    html_url = models.TextField()
    pushed_at = models.DateTimeField(null=True, blank=True)
    is_fork = models.BooleanField()
    is_archived = models.BooleanField()

    class Meta:
        db_table = "github_repositories"
        verbose_name_plural = "github repositories"
        constraints = [
            models.UniqueConstraint(fields=["github_account", "github_repo_id"], name="github_repositories_uniq"),
        ]


class GithubDailyContribution(UUIDModel):
    github_account = models.ForeignKey(GithubAccount, models.PROTECT, related_name="daily_contributions")
    contributed_on = models.DateField()
    contribution_count = models.IntegerField()
    collected_at = models.DateTimeField()

    class Meta:
        db_table = "github_daily_contributions"
        constraints = [
            models.UniqueConstraint(
                fields=["github_account", "contributed_on"], name="github_daily_contributions_uniq"
            ),
        ]


class GithubRepositoryTechnology(UUIDModel):
    repository = models.ForeignKey(GithubRepository, models.PROTECT, related_name="repository_technologies")
    technology = models.ForeignKey(
        "technologies.Technology", models.PROTECT, related_name="repository_technologies"
    )

    class Meta:
        db_table = "github_repository_technologies"
        constraints = [
            models.UniqueConstraint(
                fields=["repository", "technology"], name="github_repository_technologies_uniq"
            ),
        ]
