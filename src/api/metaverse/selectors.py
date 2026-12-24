from datetime import timedelta

from django.db.models import Max, Sum
from django.utils import timezone

from metaverse import catalog
from metaverse.models import (
    Character,
    CharacterPosition,
    ChatMessage,
    DrinkOrder,
    GachaTicketGrant,
    PointTransaction,
    StudySession,
)


def get_character(user_id):
    return Character.objects.filter(user_id=user_id).first()


def get_point_balance(user_id):
    return PointTransaction.objects.filter(user_id=user_id).aggregate(total=Sum("amount"))["total"] or 0


def get_owned_item_keys(user_id):
    rows = PointTransaction.objects.filter(user_id=user_id, item_key__isnull=False)
    return list(rows.order_by("created_at", "id").values_list("item_key", flat=True))


def get_my_items(user_id):
    return {"points": get_point_balance(user_id), "item_keys": get_owned_item_keys(user_id)}


def get_effect_ends(user_id):
    return DrinkOrder.objects.filter(user_id=user_id).aggregate(SPEED=Max("speed_ends_at"), STUDY=Max("study_ends_at"))


def get_active_effects(user_id):
    ends = get_effect_ends(user_id)
    now = timezone.now()
    return {
        name: timezone.localtime(ends[effect]).isoformat() if ends[effect] and ends[effect] > now else None
        for name, effect in (("speed_until", "SPEED"), ("study_until", "STUDY"))
    }


def get_boosted_minutes(user_id, started_at, ended_at):
    orders = DrinkOrder.objects.filter(user_id=user_id, study_starts_at__lt=ended_at, study_ends_at__gt=started_at)
    spans = (min(order.study_ends_at, ended_at) - max(order.study_starts_at, started_at) for order in orders)
    return int(sum(spans, timedelta()).total_seconds() // 60)


def get_open_ticket_grants(user_id):
    return GachaTicketGrant.objects.filter(user_id=user_id, remaining__gt=0).order_by("created_at", "id")


def get_ticket_count(user_id):
    return get_open_ticket_grants(user_id).aggregate(total=Sum("remaining"))["total"] or 0


def get_duplicate_percent(user_id):
    character = get_character(user_id)
    if character is None:
        return None
    owned = set(get_owned_item_keys(user_id))
    total = 0
    for each in catalog.gacha()["grades"]:
        pool = catalog.gacha_pool(character.avatar_key, each["grade"])
        total += each["percent"] * sum(key in owned for key in pool) / len(pool)
    return round(total, 1)


def get_my_gacha(user_id):
    return {
        "tickets": get_ticket_count(user_id),
        "duplicate_percent": get_duplicate_percent(user_id),
    }


def get_position(user_id):
    return CharacterPosition.objects.filter(user_id=user_id).first()


def get_study_session(session_id):
    return StudySession.objects.filter(pk=session_id).first()


def get_chat_messages(channel_no, size, before=None):
    rows = ChatMessage.objects.filter(channel_no=channel_no).select_related("sender").order_by("-sent_at")
    if before is not None:
        rows = rows.filter(sent_at__lt=before)
    found = list(rows[: size + 1])
    page = found[:size]
    return page, page[-1].sent_at if len(found) > size else None
