COLUMNS = ("id", "user_id", "kind", "mode", "occurred_at", "target_id", "keyword", "result_count")


def load_events(cur, kinds, user_ids, since, until):
    cur.execute(
        "SELECT id::text, user_id::text, kind, keyword, occurred_at FROM activity_events "
        "WHERE kind = ANY(%s) AND user_id = ANY(%s::uuid[]) AND occurred_at BETWEEN %s AND %s",
        (list(kinds), list(user_ids), since, until),
    )
    return [
        {"id": row[0], "user_id": row[1], "kind": row[2], "keyword": row[3], "occurred_at": row[4]}
        for row in cur.fetchall()
    ]


def insert_events(cur, events):
    if not events:
        return 0
    from psycopg2.extras import execute_values

    columns = ", ".join(COLUMNS)
    saved = execute_values(
        cur,
        f"INSERT INTO activity_events ({columns}) "
        f"SELECT {', '.join(f'v.{name}' for name in COLUMNS)} FROM (VALUES %s) AS v ({columns}) "
        "JOIN users u ON u.id = v.user_id "
        "ON CONFLICT (id) DO NOTHING RETURNING id",
        [tuple(event[name] for name in COLUMNS) for event in events],
        template="(%s::uuid, %s::uuid, %s, %s, %s::timestamptz, %s::uuid, %s::text, %s::integer)",
        page_size=500,
        fetch=True,
    )
    return len(saved)


def delete_events_before(cur, moment):
    cur.execute("DELETE FROM activity_events WHERE occurred_at < %s", (moment,))
    return cur.rowcount
