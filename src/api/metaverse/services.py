from django.db import IntegrityError, transaction
from django.utils import timezone

from accounts import services as account_services
from accounts.models import User
from common.exceptions import ApiError
from metaverse import catalog, selectors
from metaverse.models import Character, DrinkOrder, PointTransaction, StudySession
from profiles import services as profile_services


def finish_onboarding(user, answers, character):
    github_user = profile_services.prepare_onboarding(user, answers)
    with transaction.atomic():
        saved = save_character(user.pk, **character)
        profile_services.apply_onboarding(user, answers, github_user)
    return saved


def save_character(user_id, avatar_key, skin_color, outfit, nickname=None):
    if avatar_key not in catalog.avatar_keys():
        raise ApiError("UNKNOWN_AVATAR", "없는 캐릭터입니다.", 400)
    _check_outfit(user_id, avatar_key, outfit)
    with transaction.atomic():
        user = User.objects.select_for_update(no_key=True).get(pk=user_id)
        saved = selectors.get_character(user_id)
        if saved is not None and saved.avatar_key != avatar_key:
            raise ApiError("AVATAR_LOCKED", "캐릭터는 아바타를 처음 만들 때만 고를 수 있습니다.", 409)
        _apply_nickname(user, saved, nickname)
        character, _ = Character.objects.update_or_create(
            user_id=user_id, defaults={"avatar_key": avatar_key, "skin_color": skin_color, "outfit": outfit}
        )
    return character


def _apply_nickname(user, saved, nickname):
    if saved is None:
        if nickname is None:
            raise ApiError("NICKNAME_REQUIRED", "닉네임을 정해 주세요.", 400)
        account_services.change_nickname(user, nickname)
    elif nickname is not None:
        raise ApiError("NICKNAME_LOCKED", "닉네임은 아바타를 처음 만들 때만 정할 수 있습니다.", 409)


def _check_outfit(user_id, avatar_key, outfit):
    worn = [catalog.item_key_of(slot, outfit[slot]) for slot in catalog.SLOTS if outfit[slot] is not None]
    known = catalog.items()
    for item_key in worn:
        if item_key not in known or avatar_key not in known[item_key]["avatar_keys"]:
            raise ApiError("UNKNOWN_ITEM", "이 캐릭터가 입을 수 없는 옷입니다.", 400)
    paid = {item_key for item_key in worn if known[item_key]["price"] > 0}
    if paid and not paid.issubset(selectors.get_owned_item_keys(user_id)):
        raise ApiError("ITEM_NOT_OWNED", "아직 사지 않은 옷이 있습니다.", 409)


def buy_item(user_id, item_key):
    item = catalog.items().get(item_key)
    if item is None:
        raise ApiError("UNKNOWN_ITEM", "없는 상품입니다.", 400)
    with transaction.atomic():
        User.objects.select_for_update(no_key=True).get(pk=user_id)
        if item["price"] == 0 or item_key in selectors.get_owned_item_keys(user_id):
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
