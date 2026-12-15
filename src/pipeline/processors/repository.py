LOAD_ITEMS = (
    "SELECT r.id, r.payload, c.id, c.source_title, c.source_description, "
    "c.apply_starts_on, c.apply_ends_on, c.deleted_at "
    "FROM contest_raw_items r "
    "LEFT JOIN contests c ON c.raw_item_id = r.id "
    "ORDER BY r.collected_at, r.id"
)

FIELD_COLUMNS = (
    "source_title",
    "source_url",
    "source_category",
    "source_description",
    "source_published_at",
    "organizer",
    "apply_starts_on",
    "apply_ends_on",
)


def load_items(conn):
    with conn.cursor() as cur:
        cur.execute(LOAD_ITEMS)
        rows = cur.fetchall()
    return [
        {
            "raw_item_id": row[0],
            "payload": row[1],
            "contest_id": row[2],
            "source_title": row[3],
            "source_description": row[4],
            "apply_starts_on": row[5],
            "apply_ends_on": row[6],
            "deleted_at": row[7],
        }
        for row in rows
    ]


def insert_contest(conn, raw_item_id, fields, duplicate):
    columns = ", ".join(FIELD_COLUMNS)
    placeholders = ", ".join(["%s"] * len(FIELD_COLUMNS))
    deleted_at = "now()" if duplicate else "NULL"
    with conn.cursor() as cur:
        cur.execute(
            f"INSERT INTO contests (raw_item_id, {columns}, deleted_at) "
            f"VALUES (%s, {placeholders}, {deleted_at})",
            (raw_item_id, *[fields[name] for name in FIELD_COLUMNS]),
        )
    conn.commit()


def update_contest(conn, contest_id, fields):
    assignments = ", ".join(f"{name} = %s" for name in FIELD_COLUMNS)
    with conn.cursor() as cur:
        cur.execute(
            f"UPDATE contests SET {assignments}, processed_at = NULL, updated_at = now() "
            "WHERE id = %s",
            (*[fields[name] for name in FIELD_COLUMNS], contest_id),
        )
    conn.commit()
