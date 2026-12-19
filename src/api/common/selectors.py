from django.db import DatabaseError, connection
from django.db.models import Count, F, Func, TextField
from django.db.models.functions import Collate


def database_is_available() -> bool:
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except DatabaseError:
        return False
    return True


def list_most_used(rows, array_field, limit):
    counted = (
        rows.annotate(value=Func(F(array_field), function="unnest", output_field=TextField()))
        .values("value")
        .annotate(used=Count("pk", distinct=True))
        .order_by("-used", Collate("value", "C"))
    )
    return [row["value"] for row in counted[:limit]]
