from datetime import datetime, timedelta, timezone

EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)
MILLISECOND = timedelta(milliseconds=1)

ALIASES = (
    "COALESCE((SELECT json_agg(a.alias ORDER BY a.alias COLLATE \"C\") "
    "FROM technology_aliases a WHERE a.technology_id = t.id), '[]'::json)"
)

DOCUMENT_QUERY = (
    "SELECT c.id::text, c.source_title, c.summary, c.source_description, c.kind, "
    "c.is_dev_related, c.organizer, c.apply_starts_on, c.apply_ends_on, "
    "c.source_published_at, c.created_at, c.updated_at, "
    "c.source_url, c.eligibility, c.field_raw, c.field, c.region_raw, c.region, c.activity_period, c.prize, "
    "COALESCE(json_agg(json_build_object('id', t.id::text, 'name', t.name, 'aliases', " + ALIASES + ") ORDER BY t.name) "
    "FILTER (WHERE t.id IS NOT NULL), '[]'::json) "
    "FROM contests c "
    "LEFT JOIN contest_technologies ct ON ct.contest_id = c.id "
    "LEFT JOIN technologies t ON t.id = ct.technology_id "
    "WHERE c.deleted_at IS NULL AND c.id = ANY(%s::uuid[]) "
    "GROUP BY c.id"
)


def to_millis(value):
    return (value.astimezone(timezone.utc) - EPOCH) // MILLISECOND


def to_iso(value):
    if value is None:
        return None
    return value.astimezone(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def load_versions(conn):
    with conn.cursor() as cur:
        cur.execute("SELECT id::text, updated_at FROM contests WHERE deleted_at IS NULL")
        return {row[0]: to_millis(row[1]) for row in cur.fetchall()}


def load_documents(conn, ids):
    if not ids:
        return []
    with conn.cursor() as cur:
        cur.execute(DOCUMENT_QUERY, (list(ids),))
        rows = cur.fetchall()
    return [build_document(row) for row in rows]


def build_document(row):
    technologies = row[20]
    return {
        "id": row[0],
        "source_title": row[1],
        "summary": row[2],
        "source_description": row[3],
        "kind": row[4],
        "is_dev_related": row[5],
        "organizer": row[6],
        "apply_starts_on": row[7].isoformat() if row[7] else None,
        "apply_ends_on": row[8].isoformat() if row[8] else None,
        "source_published_at": to_iso(row[9]),
        "created_at": to_iso(row[10]),
        "updated_at": to_iso(row[11]),
        "source_url": row[12],
        "eligibility": list(row[13] or []),
        "field_raw": row[14],
        "field": list(row[15] or []),
        "region_raw": row[16],
        "region": row[17],
        "activity_period": row[18],
        "prize": row[19],
        "technology_ids": [item["id"] for item in technologies],
        "technologies": technologies,
    }
