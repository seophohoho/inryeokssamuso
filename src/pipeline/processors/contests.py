import logging

from processors import contest_parser, repository

logger = logging.getLogger(__name__)


def build_fields(payload):
    fields = {
        "source_title": payload.get("title"),
        "source_url": payload.get("link"),
        "source_category": payload.get("category"),
        "source_description": payload.get("description"),
        "source_published_at": contest_parser.parse_published_at(payload.get("pub_date")),
    }
    fields.update(contest_parser.parse_description(payload.get("description")))
    return fields


def process(conn, repo=repository):
    items = repo.load_items(conn)
    alive_keys = {}
    for item in items:
        if item["contest_id"] and item["deleted_at"] is None:
            key = contest_parser.dedup_key(
                item["source_title"], item["apply_starts_on"], item["apply_ends_on"]
            )
            alive_keys.setdefault(key, item["contest_id"])
    created = updated = duplicated = failed = 0
    for item in items:
        try:
            fields = build_fields(item["payload"])
            if not fields["source_title"] or not fields["source_url"]:
                raise ValueError("제목이나 링크가 없습니다.")
            if item["contest_id"] is None:
                key = contest_parser.dedup_key(
                    fields["source_title"], fields["apply_starts_on"], fields["apply_ends_on"]
                )
                duplicate = key in alive_keys
                repo.insert_contest(conn, item["raw_item_id"], fields, duplicate)
                if duplicate:
                    duplicated += 1
                else:
                    alive_keys[key] = item["raw_item_id"]
                    created += 1
            elif _changed(item, fields):
                repo.update_contest(conn, item["contest_id"], fields)
                updated += 1
        except Exception:
            conn.rollback()
            logger.exception("공고 가공에 실패했습니다: %s", item["raw_item_id"])
            failed += 1
    return {"created": created, "updated": updated, "duplicated": duplicated, "failed": failed}


def _changed(item, fields):
    return (
        item["source_title"] != fields["source_title"]
        or item["source_description"] != fields["source_description"]
    )
