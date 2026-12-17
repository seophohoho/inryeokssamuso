from django.db.models import Sum

from metaverse.models import Character, PointTransaction


def get_character(user_id):
    return Character.objects.filter(user_id=user_id).first()


def get_point_balance(user_id):
    return PointTransaction.objects.filter(user_id=user_id).aggregate(total=Sum("amount"))["total"] or 0


def get_owned_item_keys(user_id):
    rows = PointTransaction.objects.filter(user_id=user_id, item_key__isnull=False)
    return list(rows.order_by("created_at", "id").values_list("item_key", flat=True))


def get_my_items(user_id):
    return {"points": get_point_balance(user_id), "item_keys": get_owned_item_keys(user_id)}
