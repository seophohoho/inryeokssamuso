import logging
import secrets
import time
import uuid
from datetime import timedelta

import jwt
from django.conf import settings
from django.db import IntegrityError, transaction
from django.db.models import Value
from django.db.models.functions import Least
from django.utils import timezone

from accounts import services as account_services
from accounts.models import User
from common.exceptions import ApiError
from metaverse import catalog, selectors
from metaverse.models import (
    Character,
    CharacterPosition,
    ChatMessage,
    DrinkOrder,
    GachaDraw,
    GachaPull,
    GachaTicketGrant,
    Guide,
    Pet,
    PointTransaction,
    StudySession,
)
from profiles import services as profile_services

logger = logging.getLogger(__name__)

TICKET_SECONDS = 60
DICE = secrets.SystemRandom()
POSITION_FIELDS = ("map_key", "x", "y", "direction", "updated_at")


def finish_onboarding(user, answers, character):
    profile_services.check_onboarding(user, answers)
    with transaction.atomic():
        saved = save_character(user.pk, **character)
        profile_services.apply_onboarding(user, answers)
    return saved


def save_character(user_id, avatar_key, skin_color, outfit, nickname=None):
    if avatar_key not in catalog.avatar_keys():
        raise ApiError("UNKNOWN_AVATAR", "없는 캐릭터입니다.", 400)
    outfit = catalog.full_outfit(outfit)
    worn = _worn_items(avatar_key, outfit)
    with transaction.atomic():
        user = User.objects.select_for_update(no_key=True).get(pk=user_id)
        saved = selectors.get_character(user_id)
        if saved is not None and saved.avatar_key != avatar_key:
            raise ApiError("AVATAR_LOCKED", "캐릭터는 아바타를 처음 만들 때만 고를 수 있습니다.", 409)
        missing = _missing_items(user_id, worn, is_first=saved is None)
        _apply_nickname(user, saved, nickname)
        values = {"avatar_key": avatar_key, "skin_color": skin_color, "outfit": outfit}
        character, _ = Character.objects.update_or_create(
            user_id=user_id, defaults=values, create_defaults={**values, "pending_guides": Guide.values}
        )
        if saved is None:
            _grant_starter(user_id, missing)
    return character


def finish_guide(user_id, guide_key):
    if guide_key not in Guide.values:
        raise ApiError("UNKNOWN_GUIDE", "없는 가이드입니다.", 400)
    with transaction.atomic():
        character = Character.objects.select_for_update(no_key=True).filter(user_id=user_id).first()
        if character is None:
            raise ApiError("NOT_FOUND", "캐릭터가 없습니다.", 404)
        if guide_key in character.pending_guides:
            character.pending_guides = [key for key in character.pending_guides if key != guide_key]
            character.save(update_fields=["pending_guides"])


def _apply_nickname(user, saved, nickname):
    if saved is None or user.nickname is None:
        if nickname is None:
            raise ApiError("NICKNAME_REQUIRED", "닉네임을 정해 주세요.", 400)
        account_services.change_nickname(user, nickname)
    elif nickname is not None:
        raise ApiError("NICKNAME_LOCKED", "닉네임은 아바타를 처음 만들 때만 정할 수 있습니다.", 409)


def _worn_items(avatar_key, outfit):
    worn = [catalog.item_key_of(slot, outfit[slot]) for slot in catalog.SLOTS if outfit[slot] is not None]
    known = catalog.items()
    for item_key in worn:
        if item_key not in known or avatar_key not in known[item_key]["avatar_keys"]:
            raise ApiError("UNKNOWN_ITEM", "이 캐릭터가 입을 수 없는 옷입니다.", 400)
    return worn


def _missing_items(user_id, worn, is_first):
    owned = set(selectors.get_owned_item_keys(user_id))
    missing = [item_key for item_key in worn if item_key not in owned]
    if any(not is_first or not catalog.is_given_at_start(item_key) for item_key in missing):
        raise ApiError("ITEM_NOT_OWNED", "가지고 있지 않은 옷이 있습니다.", 409)
    return missing


def _grant_starter(user_id, item_keys):
    grant = PointTransaction.Kind.GRANT
    PointTransaction.objects.bulk_create(
        [
            PointTransaction(user_id=user_id, kind=grant, amount=catalog.points()["starter_points"]),
            *(PointTransaction(user_id=user_id, kind=grant, amount=0, item_key=item_key) for item_key in item_keys),
        ]
    )


def buy_item(user_id, item_key):
    item = catalog.items().get(item_key)
    if item is None:
        raise ApiError("UNKNOWN_ITEM", "없는 상품입니다.", 400)
    with transaction.atomic():
        User.objects.select_for_update(no_key=True).get(pk=user_id)
        if item_key in selectors.get_owned_item_keys(user_id):
            raise ApiError("ALREADY_OWNED", "이미 가진 상품입니다.", 409)
        if selectors.get_point_balance(user_id) < item["price"]:
            raise ApiError("NOT_ENOUGH_POINTS", "포인트가 모자랍니다.", 409)
        PointTransaction.objects.create(
            user_id=user_id,
            kind=PointTransaction.Kind.PURCHASE,
            amount=-item["price"],
            item_key=item_key,
        )
        _add_pets(user_id, [item_key])
        return {"item_key": item_key, "points": selectors.get_point_balance(user_id)}


def _add_pets(user_id, item_keys):
    Pet.objects.bulk_create(Pet(user_id=user_id, pet_key=pet_key) for pet_key in catalog.pet_keys_of(item_keys))


def rename_pet(user_id, pet_key, nickname):
    pet = selectors.get_pet(user_id, pet_key)
    if pet is None:
        raise ApiError("NOT_FOUND", "가지고 있지 않은 펫입니다.", 404)
    pet.nickname = nickname
    pet.save(update_fields=["nickname"])
    return {"pet_key": pet.pet_key, "nickname": pet.nickname}


def save_active_pet(user_id, pet_key):
    character = selectors.get_character(user_id)
    if character is None:
        raise ApiError("CHARACTER_REQUIRED", "캐릭터를 먼저 만들어 주세요.", 409)
    pet = None if pet_key is None else selectors.get_pet(user_id, pet_key)
    if pet is None and pet_key is not None:
        raise ApiError("PET_NOT_OWNED", "가지고 있지 않은 펫입니다.", 409)
    character.active_pet = pet
    character.save(update_fields=["active_pet"])
    return selectors.get_my_pets(user_id)


def order_drink(user_id, drink_key, replaces_until=None):
    drink = catalog.drinks().get(drink_key)
    if drink is None:
        raise ApiError("UNKNOWN_DRINK", "없는 음료입니다.", 400)
    with transaction.atomic():
        User.objects.select_for_update(no_key=True).get(pk=user_id)
        if selectors.get_point_balance(user_id) < drink["price"]:
            raise ApiError("NOT_ENOUGH_POINTS", "포인트가 모자랍니다.", 409)
        now = timezone.now()
        starts_at = now
        active = selectors.get_last_active_order(user_id, now)
        if active and active.drink_key == drink_key:
            starts_at = active.effect_ends_at
        elif active:
            if active.effect_ends_at != replaces_until:
                raise ApiError("OTHER_DRINK_ACTIVE", "마신 음료의 남은 시간이 달라졌습니다. 다시 골라 주세요.", 409)
            DrinkOrder.objects.filter(user_id=user_id, effect_ends_at__gt=now).update(
                effect_starts_at=Least("effect_starts_at", Value(now)), effect_ends_at=now
            )
        order = DrinkOrder.objects.create(
            user_id=user_id,
            drink_key=drink_key,
            effect_starts_at=starts_at,
            effect_ends_at=starts_at + timedelta(minutes=drink["minutes"]),
        )
        PointTransaction.objects.create(
            user_id=user_id,
            kind=PointTransaction.Kind.ORDER,
            amount=-drink["price"],
            drink_order=order,
        )
        return {
            "id": str(order.pk),
            "drink_key": drink_key,
            "price": drink["price"],
            "points": selectors.get_point_balance(user_id),
            "active_drink": selectors.get_active_drink(user_id),
        }


def grant_gacha_tickets(user_id):
    kinds = GachaTicketGrant.Kind
    due = [(kinds.DAILY, timezone.localdate().isoformat(), "오늘의 티켓", catalog.gacha()["daily_ticket_count"])]
    due += [
        (kinds.EVENT, event["event_key"], event["name"], event["ticket_count"])
        for event in catalog.gacha()["events"]
    ]
    with transaction.atomic():
        User.objects.select_for_update(no_key=True).get(pk=user_id)
        grants = GachaTicketGrant.objects.filter(user_id=user_id, grant_key__in=[key for _, key, _, _ in due])
        given = set(grants.values_list("kind", "grant_key"))
        fresh = [each for each in due if each[:2] not in given]
        GachaTicketGrant.objects.bulk_create(
            GachaTicketGrant(user_id=user_id, kind=kind, grant_key=key, ticket_count=count, remaining=count)
            for kind, key, _, count in fresh
        )
    return [{"kind": str(kind), "name": name, "ticket_count": count} for kind, _, name, count in fresh]


def _grant_on_entry(user_id):
    try:
        return grant_gacha_tickets(user_id)
    except Exception:
        logger.exception("gacha tickets were not granted to %s", user_id)
        return []


def pull_gacha(user_id, pull_id, draw_count, paid_with):
    try:
        with transaction.atomic():
            User.objects.select_for_update(no_key=True).get(pk=user_id)
            pull = GachaPull.objects.filter(pk=pull_id).first()
            if pull is None:
                pull = _new_pull(user_id, pull_id, draw_count, paid_with)
            elif (pull.user_id, pull.draw_count, pull.paid_with) != (user_id, draw_count, paid_with):
                raise ApiError("PULL_ID_TAKEN", "쓸 수 없는 뽑기 번호입니다.", 409)
            return {
                "pull": pull,
                "draws": list(pull.draws.order_by("position")),
                "points": selectors.get_point_balance(user_id),
                **selectors.get_my_gacha(user_id),
            }
    except IntegrityError as error:
        raise ApiError("PULL_ID_TAKEN", "쓸 수 없는 뽑기 번호입니다.", 409) from error


def _new_pull(user_id, pull_id, draw_count, paid_with):
    character = selectors.get_character(user_id)
    if character is None:
        raise ApiError("CHARACTER_REQUIRED", "캐릭터를 먼저 만들어 주세요.", 409)
    pull = GachaPull(pk=pull_id, user_id=user_id, draw_count=draw_count, paid_with=paid_with)
    if paid_with == GachaPull.PaidWith.TICKET:
        _spend_tickets(user_id, draw_count)
        pull.save(force_insert=True)
    else:
        _pay_points(pull)
    _draw_items(pull, character.avatar_key)
    return pull


def _spend_tickets(user_id, count):
    if selectors.get_ticket_count(user_id) < count:
        raise ApiError("NOT_ENOUGH_TICKETS", "티켓이 모자랍니다.", 409)
    for grant in selectors.get_open_ticket_grants(user_id):
        used = min(grant.remaining, count)
        grant.remaining -= used
        grant.save(update_fields=["remaining"])
        count -= used
        if not count:
            return


def _pay_points(pull):
    price = catalog.gacha()["draw_price"] * pull.draw_count
    if selectors.get_point_balance(pull.user_id) < price:
        raise ApiError("NOT_ENOUGH_POINTS", "포인트가 모자랍니다.", 409)
    pull.save(force_insert=True)
    PointTransaction.objects.create(
        user_id=pull.user_id, kind=PointTransaction.Kind.GACHA, amount=-price, gacha_pull=pull
    )


def _draw_items(pull, avatar_key):
    owned = set(selectors.get_owned_item_keys(pull.user_id))
    draws, prizes = [], []
    for position in range(pull.draw_count):
        grade, item_key = _roll(avatar_key)
        is_duplicate = item_key in owned
        draws.append(
            GachaDraw(pull=pull, position=position, grade=grade, item_key=item_key, is_duplicate=is_duplicate)
        )
        if not is_duplicate:
            owned.add(item_key)
            prizes.append(
                PointTransaction(
                    user_id=pull.user_id, kind=PointTransaction.Kind.PRIZE, amount=0, item_key=item_key
                )
            )
    GachaDraw.objects.bulk_create(draws)
    PointTransaction.objects.bulk_create(prizes)
    _add_pets(pull.user_id, [prize.item_key for prize in prizes])


def _roll(avatar_key):
    grades = catalog.gacha()["grades"]
    grade = DICE.choices([each["grade"] for each in grades], weights=[each["percent"] for each in grades])[0]
    return grade, DICE.choice(catalog.gacha_pool(avatar_key, grade))


def start_study(user_id):
    now = timezone.now()
    try:
        with transaction.atomic():
            StudySession.objects.filter(user_id=user_id, ended_at__isnull=True, discarded_at__isnull=True).update(
                discarded_at=now
            )
            return StudySession.objects.create(user_id=user_id, started_at=now)
    except IntegrityError as error:
        raise ApiError("STUDY_ALREADY_STARTED", "공부 모드가 이미 시작됐습니다.", 409) from error


def end_study(user_id, session_id):
    now = timezone.now()
    with transaction.atomic():
        ended = StudySession.objects.filter(
            pk=session_id, user_id=user_id, ended_at__isnull=True, discarded_at__isnull=True
        ).update(ended_at=now)
        session = StudySession.objects.filter(pk=session_id, user_id=user_id).first()
        if session is None:
            raise ApiError("NOT_FOUND", "공부 기록이 없습니다.", 404)
        if ended == 0:
            raise ApiError("STUDY_ALREADY_ENDED", "이미 끝난 공부 기록입니다.", 409)
        minutes = int((now - session.started_at).total_seconds() // 60)
        bonus = selectors.get_drink_bonus(user_id, session.started_at, now) if minutes else 0
        earned = minutes * catalog.points()["study_points_per_minute"] + bonus
        if earned > 0:
            PointTransaction.objects.create(
                user_id=user_id,
                kind=PointTransaction.Kind.STUDY,
                amount=earned,
                study_session=session,
            )
        if minutes > 0:
            profile_services.add_study_minutes(user_id, minutes)
        return {
            "id": str(session.pk),
            "started_at": timezone.localtime(session.started_at).isoformat(),
            "ended_at": timezone.localtime(now).isoformat(),
            "minutes": minutes,
            "earned_points": earned,
            "bonus_points": bonus,
            "points": selectors.get_point_balance(user_id),
        }


def issue_ticket(user):
    character = selectors.get_character(user.pk)
    if character is None:
        raise ApiError("CHARACTER_REQUIRED", "캐릭터를 먼저 만들어 주세요.", 409)
    if user.nickname is None:
        raise ApiError("NICKNAME_REQUIRED", "닉네임을 정해 주세요.", 409)
    position = selectors.get_position(user.pk)
    now = int(time.time())
    claims = {
        "sub": str(user.pk),
        "nickname": user.nickname,
        "avatar_key": character.avatar_key,
        "skin_color": character.skin_color,
        "outfit": catalog.full_outfit(character.outfit),
        "position": position and {name: getattr(position, name) for name in ("map_key", "x", "y", "direction")},
        "active_drink": selectors.get_active_drink(user.pk),
        "pet": selectors.get_active_pet(user.pk),
        "iat": now,
        "exp": now + TICKET_SECONDS,
    }
    ticket = jwt.encode(claims, settings.REALTIME_TICKET_SECRET, algorithm="HS256")
    return {"ticket": ticket, "expires_in": TICKET_SECONDS, "gacha_tickets": _grant_on_entry(user.pk)}


def _require_user(user_id):
    if not User.objects.filter(pk=user_id, deleted_at__isnull=True).exists():
        raise ApiError("NOT_FOUND", "사용자가 없습니다.", 404)


def save_chat_message(sender_id, channel_no, content, sent_at):
    _require_user(sender_id)
    return ChatMessage.objects.create(sender_id=sender_id, channel_no=channel_no, content=content, sent_at=sent_at)


def start_study_for(user_id):
    _require_user(user_id)
    return start_study(user_id)


def end_study_session(session_id):
    session = selectors.get_study_session(session_id)
    if session is None:
        raise ApiError("NOT_FOUND", "공부 기록이 없습니다.", 404)
    return end_study(session.user_id, session_id)


def save_positions(positions):
    latest = {p["user_id"]: p for p in sorted(positions, key=lambda p: p["updated_at"])}
    with transaction.atomic():
        users = User.objects.select_for_update(no_key=True).filter(pk__in=latest, deleted_at__isnull=True)
        known = list(users.order_by("pk").values_list("pk", flat=True))
        rows = {row.user_id: row for row in CharacterPosition.objects.filter(user_id__in=known)}
        changed, added = [], []
        for user_id in known:
            value, row = latest[user_id], rows.get(user_id)
            if row is None:
                added.append(CharacterPosition(id=uuid.uuid4(), **value))
            elif row.updated_at < value["updated_at"]:
                for name in POSITION_FIELDS:
                    setattr(row, name, value[name])
                changed.append(row)
        for row in CharacterPosition.objects.bulk_create(added):
            row.updated_at = latest[row.user_id]["updated_at"]
            changed.append(row)
        CharacterPosition.objects.bulk_update(changed, POSITION_FIELDS)
    failed = [{"user_id": str(user_id), "code": "NOT_FOUND"} for user_id in latest.keys() - set(known)]
    return {"saved_count": len(changed), "failed": failed}
