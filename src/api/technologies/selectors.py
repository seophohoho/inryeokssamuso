from technologies.models import Technology


def list_technologies():
    return [{"id": str(item.pk), "name": item.name} for item in Technology.objects.order_by("name")]


def count_existing(ids):
    return Technology.objects.filter(pk__in=ids).count()
