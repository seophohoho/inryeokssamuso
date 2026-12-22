from technologies.models import Technology


def list_technologies():
    return [to_item(item) for item in Technology.objects.prefetch_related("aliases").order_by("name")]


def count_existing(ids):
    return Technology.objects.filter(pk__in=ids).count()


def to_item(technology):
    return {
        "id": str(technology.pk),
        "name": technology.name,
        "aliases": sorted(alias.alias for alias in technology.aliases.all()),
    }


def from_document(items):
    return [{"id": item["id"], "name": item["name"], "aliases": item.get("aliases") or []} for item in items or []]
