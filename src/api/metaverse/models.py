from django.conf import settings
from django.db import models

from common.models import CreatedModel, SoftDeleteModel, UpdatedModel, UUIDModel


class Direction(models.TextChoices):
    UP = "UP"
    DOWN = "DOWN"
    LEFT = "LEFT"
    RIGHT = "RIGHT"


class Character(UUIDModel, CreatedModel, UpdatedModel):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, models.PROTECT, related_name="character")
    avatar_key = models.CharField(max_length=50)

    class Meta:
        db_table = "characters"


class CharacterPosition(UUIDModel, UpdatedModel):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, models.PROTECT, related_name="character_position")
    map_key = models.CharField(max_length=50)
    x = models.FloatField()
    y = models.FloatField()
    direction = models.CharField(max_length=10, choices=Direction.choices)

    class Meta:
        db_table = "character_positions"


class ChatMessage(UUIDModel, CreatedModel, SoftDeleteModel):
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, models.PROTECT, related_name="chat_messages")
    map_key = models.CharField(max_length=50)
    channel_no = models.SmallIntegerField()
    content = models.CharField(max_length=500)
    sent_at = models.DateTimeField()

    class Meta:
        db_table = "chat_messages"
