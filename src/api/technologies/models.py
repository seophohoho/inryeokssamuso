from django.db import models

from common.models import CreatedModel, UUIDModel


class Technology(UUIDModel, CreatedModel):
    name = models.CharField(max_length=50, unique=True)

    class Meta:
        db_table = "technologies"
        verbose_name_plural = "technologies"

    def __str__(self):
        return self.name


class TechnologyAlias(UUIDModel):
    technology = models.ForeignKey(Technology, models.PROTECT, related_name="aliases")
    alias = models.CharField(max_length=50, unique=True)

    class Meta:
        db_table = "technology_aliases"
        verbose_name_plural = "technology aliases"

    def __str__(self):
        return self.alias
