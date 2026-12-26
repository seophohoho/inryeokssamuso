from datetime import timedelta

from django.db.models import Sum
from django.utils import timezone

from metaverse import catalog
from metaverse.models import (
    Character,
    CharacterPosition,
    ChatMessage,
    DrinkOrder,
    GachaTicketGrant,
    Pet,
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


def get_pets(user_id):
    return Pet.objects.filter(user_id=user_id, pet_key__in=catalog.pet_keys())


def get_pet(user_id, pet_key):
    return get_pets(user_id).filter(pet_key=pet_key).first()


def get_active_pet(user_id):
    return get_pets(user_id).filter(active_characters__user_id=user_id).values("pet_key", "nickname").first()


def get_my_pets(user_id):
    active = get_active_pet(user_id)
    return {
        "items": list(get_pets(user_id).order_by("created_at", "id").values("pet_key", "nickname")),
        "active_pet_key": active and active["pet_key"],
    }


def get_last_active_order(user_id, now):
    orders = DrinkOrder.objects.filter(user_id=user_id, drink_key__in=catalog.drinks(), effect_ends_at__gt=now)
    return orders.order_by("-effect_ends_at").first()


def get_active_drink(user_id):
    order = get_last_active_order(user_id, timezone.now())
    if order is None:
        return {"drink_key": None, "until": None}
    return {"drink_key": order.drink_key, "until": timezone.localtime(order.effect_ends_at).isoformat()}


def get_drink_bonus(user_id, started_at, ended_at):
    drinks = catalog.drinks()
    orders = DrinkOrder.objects.filter(
        user_id=user_id, drink_key__in=drinks, effect_starts_at__lt=ended_at, effect_ends_at__gt=started_at
    )
    weighted = (
        (min(order.effect_ends_at, ended_at) - max(order.effect_starts_at, started_at))
        * drinks[order.drink_key]["study_bonus_per_minute"]
        for order in orders
    )
    return sum(weighted, timedelta()) // timedelta(minutes=1)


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
