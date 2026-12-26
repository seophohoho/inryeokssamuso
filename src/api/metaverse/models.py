from django.conf import settings
from django.db import models
from django.db.models import F, Q
from django.db.models.functions import Now

from common.models import CreatedModel, SoftDeleteModel, UpdatedModel, UUIDModel

PET_KEY_MAX_LENGTH = 50
PET_NICKNAME_MAX_LENGTH = 30


class Direction(models.TextChoices):
    N = "N"
    NE = "NE"
    E = "E"
    SE = "SE"
    S = "S"
    SW = "SW"
    W = "W"
    NW = "NW"


class Guide(models.TextChoices):
    MOVE = "MOVE"
    BOARD = "BOARD"
    STUDY = "STUDY"


class Pet(UUIDModel, CreatedModel, UpdatedModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, models.PROTECT, related_name="pets")
    pet_key = models.CharField(max_length=PET_KEY_MAX_LENGTH)
    nickname = models.CharField(max_length=PET_NICKNAME_MAX_LENGTH, null=True, blank=True)

    class Meta:
        db_table = "pets"
        constraints = [models.UniqueConstraint(fields=["user", "pet_key"], name="pets_user_pet_key_uniq")]


class Character(UUIDModel, CreatedModel, UpdatedModel):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, models.PROTECT, related_name="character")
    avatar_key = models.CharField(max_length=50)
    skin_color = models.CharField(max_length=7)
    outfit = models.JSONField(db_default={})
    pending_guides = models.JSONField(db_default=[])
    active_pet = models.ForeignKey(Pet, models.PROTECT, null=True, blank=True, related_name="active_characters")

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
    channel_no = models.SmallIntegerField()
    content = models.CharField(max_length=500)
    sent_at = models.DateTimeField()

    class Meta:
        db_table = "chat_messages"
        indexes = [models.Index(fields=["channel_no", "sent_at"], name="chat_messages_channel_sent_idx")]


class StudySession(UUIDModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, models.PROTECT, related_name="study_sessions")
    started_at = models.DateTimeField(db_default=Now())
    ended_at = models.DateTimeField(null=True, blank=True)
    discarded_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "study_sessions"
        constraints = [
            models.UniqueConstraint(
                fields=["user"],
                condition=Q(ended_at__isnull=True, discarded_at__isnull=True),
                name="study_sessions_open_uniq",
            ),
        ]


class DrinkOrder(UUIDModel, CreatedModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, models.PROTECT, related_name="drink_orders")
    drink_key = models.CharField(max_length=50)
    effect_starts_at = models.DateTimeField(null=True, blank=True)
    effect_ends_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "drink_orders"


class GachaGrade(models.TextChoices):
    COMMON = "COMMON"
    RARE = "RARE"
    EPIC = "EPIC"
    LEGENDARY = "LEGENDARY"


class GachaTicketGrant(UUIDModel, CreatedModel):
    class Kind(models.TextChoices):
        DAILY = "DAILY"
        EVENT = "EVENT"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, models.PROTECT, related_name="gacha_ticket_grants")
    kind = models.CharField(max_length=20, choices=Kind.choices)
    grant_key = models.CharField(max_length=50)
    ticket_count = models.SmallIntegerField()
    remaining = models.SmallIntegerField()

    class Meta:
        db_table = "gacha_ticket_grants"
        constraints = [
            models.UniqueConstraint(fields=["user", "kind", "grant_key"], name="gacha_ticket_grants_key_uniq"),
            models.CheckConstraint(
                condition=Q(remaining__gte=0) & Q(remaining__lte=F("ticket_count")),
                name="gacha_ticket_grants_remaining_check",
            ),
        ]


class GachaPull(UUIDModel, CreatedModel):
    class PaidWith(models.TextChoices):
        POINT = "POINT"
        TICKET = "TICKET"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, models.PROTECT, related_name="gacha_pulls")
    draw_count = models.SmallIntegerField()
    paid_with = models.CharField(max_length=20, choices=PaidWith.choices)

    class Meta:
        db_table = "gacha_pulls"


class GachaDraw(UUIDModel):
    pull = models.ForeignKey(GachaPull, models.PROTECT, related_name="draws")
    position = models.SmallIntegerField()
    grade = models.CharField(max_length=20, choices=GachaGrade.choices)
    item_key = models.CharField(max_length=80)
    is_duplicate = models.BooleanField()

    class Meta:
        db_table = "gacha_draws"
        constraints = [
            models.UniqueConstraint(fields=["pull", "position"], name="gacha_draws_position_uniq"),
        ]


class PointTransaction(UUIDModel, CreatedModel):
    class Kind(models.TextChoices):
        STUDY = "STUDY"
        PURCHASE = "PURCHASE"
        ORDER = "ORDER"
        GRANT = "GRANT"
        GACHA = "GACHA"
        PRIZE = "PRIZE"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, models.PROTECT, related_name="point_transactions")
    kind = models.CharField(max_length=20, choices=Kind.choices)
    amount = models.IntegerField()
    study_session = models.OneToOneField(
        StudySession, models.PROTECT, null=True, blank=True, related_name="point_transaction"
    )
    item_key = models.CharField(max_length=80, null=True, blank=True)
    drink_order = models.OneToOneField(DrinkOrder, models.PROTECT, null=True, blank=True, related_name="point_transaction")
    gacha_pull = models.OneToOneField(GachaPull, models.PROTECT, null=True, blank=True, related_name="point_transaction")

    class Meta:
        db_table = "point_transactions"
        constraints = [
            models.UniqueConstraint(
                fields=["user", "item_key"],
                condition=Q(item_key__isnull=False),
                name="point_transactions_item_uniq",
            ),
        ]
