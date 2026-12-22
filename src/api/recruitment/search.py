from datetime import datetime

from django.utils import timezone

from technologies import selectors as technology_selectors

INDEX = "recruitment_posts"
LIST_FIELDS = [
    "id",
    "kind",
    "title",
    "status",
    "roles",
    "technologies",
    "author",
    "contest_id",
    "contest_title",
    "contest_url",
    "external_url",
    "created_at",
]


def to_item(source):
    item = {name: source.get(name) for name in LIST_FIELDS}
    item["roles"] = source.get("roles") or []
    item["technologies"] = technology_selectors.from_document(source.get("technologies"))
    item["created_at"] = _to_seoul(source.get("created_at"))
    return item


def _to_seoul(value):
    if not value:
        return None
    return timezone.localtime(datetime.fromisoformat(value)).isoformat()
