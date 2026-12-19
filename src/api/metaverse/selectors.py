from django.db.models import Sum

from metaverse.models import Character, CharacterPosition, ChatMessage, PointTransaction, StudySession


def get_character(user_id):
    return Character.objects.filter(user_id=user_id).first()


def get_point_balance(user_id):
    return PointTransaction.objects.filter(user_id=user_id).aggregate(total=Sum("amount"))["total"] or 0


def get_owned_item_keys(user_id):
    rows = PointTransaction.objects.filter(user_id=user_id, item_key__isnull=False)
    return list(rows.order_by("created_at", "id").values_list("item_key", flat=True))


def get_my_items(user_id):
    return {"points": get_point_balance(user_id), "item_keys": get_owned_item_keys(user_id)}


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
