LOAD_ITEMS = (
    "SELECT r.id, r.payload, c.id, c.source_title, c.source_description, "
    "c.apply_starts_on, c.apply_ends_on, c.deleted_at, c.organizer "
    "FROM contest_raw_items r "
    "LEFT JOIN contests c ON c.raw_item_id = r.id "
    "ORDER BY r.collected_at, r.id"
)

LOAD_ALIVE_CONTESTS = (
    "SELECT c.id, c.source_title, c.organizer, c.apply_starts_on, c.apply_ends_on, "
    "EXISTS (SELECT 1 FROM recruitment_posts p "
    "WHERE p.contest_id = c.id AND p.deleted_at IS NULL) AS referenced "
    "FROM contests c WHERE c.deleted_at IS NULL "
    "ORDER BY referenced DESC, c.created_at, c.id"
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
            "organizer": row[8],
        }
        for row in rows
    ]


def load_alive_contests(conn):
    with conn.cursor() as cur:
        cur.execute(LOAD_ALIVE_CONTESTS)
        rows = cur.fetchall()
    return [
        {
            "id": row[0],
            "source_title": row[1],
            "organizer": row[2],
            "apply_starts_on": row[3],
            "apply_ends_on": row[4],
            "referenced": row[5],
        }
        for row in rows
    ]


def delete_contest(conn, contest_id):
    with conn.cursor() as cur:
        cur.execute(
            "UPDATE contests SET deleted_at = now(), updated_at = now() WHERE id = %s",
            (contest_id,),
        )
    conn.commit()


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


def load_unclassified(conn):
    with conn.cursor() as cur:
        cur.execute(
            "SELECT id, source_title, source_category, source_description "
            "FROM contests WHERE deleted_at IS NULL AND processed_at IS NULL "
            "ORDER BY created_at, id"
        )
        rows = cur.fetchall()
    return [
        {
            "id": row[0],
            "source_title": row[1],
            "source_category": row[2],
            "source_description": row[3],
        }
        for row in rows
    ]


def load_technologies(conn):
    with conn.cursor() as cur:
        cur.execute("SELECT id, name FROM technologies")
        technologies = {row[1]: row[0] for row in cur.fetchall()}
        cur.execute(
            "SELECT t.name, a.alias FROM technology_aliases a "
            "JOIN technologies t ON t.id = a.technology_id"
        )
        aliases = {row[1]: row[0] for row in cur.fetchall()}
    return technologies, aliases


def save_classification(conn, contest_id, result, technology_ids):
    with conn.cursor() as cur:
        cur.execute(
            "UPDATE contests SET kind = %s, is_dev_related = %s, "
            "processed_at = now(), updated_at = now() WHERE id = %s",
            (result["kind"], result["is_dev_related"], contest_id),
        )
        cur.execute("DELETE FROM contest_technologies WHERE contest_id = %s", (contest_id,))
        for technology_id in technology_ids:
            cur.execute(
                "INSERT INTO contest_technologies (contest_id, technology_id) VALUES (%s, %s)",
                (contest_id, technology_id),
            )
    conn.commit()


def load_without_detail(conn, limit):
    with conn.cursor() as cur:
        cur.execute(
            "SELECT id, source_url, source_title, organizer FROM contests "
            "WHERE deleted_at IS NULL AND is_dev_related AND summary IS NULL "
            "ORDER BY created_at, id LIMIT %s",
            (limit,),
        )
        rows = cur.fetchall()
    return [{"id": row[0], "source_url": row[1], "source_title": row[2], "organizer": row[3]} for row in rows]


def save_detail(conn, contest_id, detail, summary):
    with conn.cursor() as cur:
        cur.execute(
            "UPDATE contests SET eligibility = %s, field_raw = %s, field = %s, region_raw = %s, region = %s, "
            "activity_period = %s, prize = %s, summary = %s, updated_at = now() WHERE id = %s",
            (
                detail["eligibility"],
                detail["field_raw"],
                detail["field"],
                detail["region_raw"],
                detail["region"],
                detail["activity_period"],
                detail["prize"],
                summary,
                contest_id,
            ),
        )
    conn.commit()
