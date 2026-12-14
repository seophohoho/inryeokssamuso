from django.db import models

from common.models import UUIDModel


class DailyTechnologyStat(UUIDModel):
    stat_date = models.DateField()
    technology = models.ForeignKey("technologies.Technology", models.PROTECT, related_name="daily_stats")
    demand_post_count = models.IntegerField()
    supply_user_count = models.IntegerField()
    aggregated_at = models.DateTimeField()

    class Meta:
        db_table = "daily_technology_stats"
        constraints = [
            models.UniqueConstraint(fields=["stat_date", "technology"], name="daily_technology_stats_uniq"),
        ]


class DailyRecruitmentStat(UUIDModel):
    stat_date = models.DateField(unique=True)
    open_post_count = models.IntegerField()
    created_post_count = models.IntegerField()
    closed_post_count = models.IntegerField()
    seeking_user_count = models.IntegerField()
    aggregated_at = models.DateTimeField()

    class Meta:
        db_table = "daily_recruitment_stats"


class DailyMatchingStat(UUIDModel):
    stat_date = models.DateField(unique=True)
    request_count = models.IntegerField()
    accepted_request_count = models.IntegerField()
    proposal_count = models.IntegerField()
    accepted_proposal_count = models.IntegerField()
    aggregated_at = models.DateTimeField()

    class Meta:
        db_table = "daily_matching_stats"
