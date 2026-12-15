import json
import os

CONTEST_RSS = "CONTEST_RSS"
RUNNING = "RUNNING"
SUCCEEDED = "SUCCEEDED"
FAILED = "FAILED"


def connect():
    import psycopg2

    return psycopg2.connect(
        host=os.environ["POSTGRES_HOST"],
        port=os.environ.get("POSTGRES_PORT", "5432"),
        dbname=os.environ["POSTGRES_DB"],
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
    )


def start_run(conn, source):
    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO collection_runs "
            "(source, status, started_at, fetched_count, saved_count, failed_count) "
            "VALUES (%s, %s, now(), 0, 0, 0) RETURNING id",
            (source, RUNNING),
        )
        run_id = cur.fetchone()[0]
    conn.commit()
    return run_id


def finish_run(conn, run_id, status, fetched_count, saved_count, failed_count, error_message=None):
    with conn.cursor() as cur:
        cur.execute(
            "UPDATE collection_runs SET status = %s, finished_at = now(), "
            "fetched_count = %s, saved_count = %s, failed_count = %s, error_message = %s "
            "WHERE id = %s",
            (status, fetched_count, saved_count, failed_count, error_message, run_id),
        )
    conn.commit()


def save_contest_raw_item(conn, run_id, provider, external_key, payload):
    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO contest_raw_items "
            "(provider, external_key, payload, collected_at, collection_run_id) "
            "VALUES (%s, %s, %s::jsonb, now(), %s) "
            "ON CONFLICT (provider, external_key) DO UPDATE SET "
            "payload = EXCLUDED.payload, "
            "collected_at = EXCLUDED.collected_at, "
            "collection_run_id = EXCLUDED.collection_run_id",
            (provider, external_key, json.dumps(payload, ensure_ascii=False), run_id),
        )
    conn.commit()
