import time
import uuid

import jwt
from django.conf import settings
from django.db import IntegrityError, transaction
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
    Guide,
    PointTransaction,
    StudySession,
)
from profiles import services as profile_services

TICKET_SECONDS = 60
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
    if saved is None:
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
        return {"item_key": item_key, "points": selectors.get_point_balance(user_id)}


def order_drink(user_id, drink_key):
    drink = catalog.drinks().get(drink_key)
    if drink is None:
        raise ApiError("UNKNOWN_DRINK", "없는 음료입니다.", 400)
    with transaction.atomic():
        User.objects.select_for_update(no_key=True).get(pk=user_id)
        if selectors.get_point_balance(user_id) < drink["price"]:
            raise ApiError("NOT_ENOUGH_POINTS", "포인트가 모자랍니다.", 409)
        order = DrinkOrder.objects.create(user_id=user_id, drink_key=drink_key)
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
        }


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
    rules = catalog.points()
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
        earned = min(minutes, rules["study_max_minutes"]) * rules["study_points_per_minute"]
        if earned > 0:
            PointTransaction.objects.create(
                user_id=user_id,
                kind=PointTransaction.Kind.STUDY,
                amount=earned,
                study_session=session,
            )
        return {
            "id": str(session.pk),
            "started_at": timezone.localtime(session.started_at).isoformat(),
            "ended_at": timezone.localtime(now).isoformat(),
            "minutes": minutes,
            "earned_points": earned,
            "points": selectors.get_point_balance(user_id),
        }


def issue_ticket(user):
    character = selectors.get_character(user.pk)
    if character is None:
        raise ApiError("CHARACTER_REQUIRED", "캐릭터를 먼저 만들어 주세요.", 409)
    position = selectors.get_position(user.pk)
    now = int(time.time())
    claims = {
        "sub": str(user.pk),
        "nickname": user.nickname,
        "avatar_key": character.avatar_key,
        "skin_color": character.skin_color,
        "outfit": catalog.full_outfit(character.outfit),
        "position": position and {name: getattr(position, name) for name in ("map_key", "x", "y", "direction")},
        "iat": now,
        "exp": now + TICKET_SECONDS,
    }
    ticket = jwt.encode(claims, settings.REALTIME_TICKET_SECRET, algorithm="HS256")
    return {"ticket": ticket, "expires_in": TICKET_SECONDS}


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
