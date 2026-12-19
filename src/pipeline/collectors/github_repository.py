import json

from collectors import repository

GITHUB = "GITHUB"
USER = "USER"
REPOSITORY = "REPOSITORY"
CONTRIBUTION_CALENDAR = "CONTRIBUTION_CALENDAR"
CALENDAR_KEY = "calendar"
UNIQUE_VIOLATION = "23505"

REPOSITORY_COLUMNS = (
    "github_repo_id",
    "name",
    "description",
    "primary_language",
    "topics",
    "html_url",
    "pushed_at",
    "is_fork",
    "is_archived",
)


class AccountChanged(Exception):
    pass


class AccountTaken(Exception):
    pass


def close_stale_runs(conn, message):
    with conn.cursor() as cur:
        cur.execute(
            "UPDATE collection_runs SET status = %s, finished_at = now(), error_message = %s "
            "WHERE source = %s AND status = %s",
            (repository.FAILED, message, GITHUB, repository.RUNNING),
        )
        count = cur.rowcount
    conn.commit()
    return count


def load_targets(conn, account_id=None, since=None):
    with conn.cursor() as cur:
        cur.execute(
            "SELECT a.id, a.user_id, a.login, a.github_user_id, a.consented_at "
            "FROM github_accounts a JOIN users u ON u.id = a.user_id "
            "WHERE a.deleted_at IS NULL AND u.deleted_at IS NULL "
            "AND (%(account_id)s::uuid IS NULL OR a.id = %(account_id)s::uuid) "
            "AND (%(since)s::timestamptz IS NULL OR a.last_synced_at IS NULL "
            "OR a.last_synced_at < %(since)s::timestamptz) "
            "ORDER BY a.last_synced_at NULLS FIRST, a.created_at, a.id",
            {"account_id": account_id, "since": since},
        )
        rows = cur.fetchall()
    conn.commit()
    return [
        {
            "id": row[0],
            "user_id": row[1],
            "login": row[2],
            "github_user_id": row[3],
            "consented_at": row[4],
        }
        for row in rows
    ]


def start_run(conn, account_id):
    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO collection_runs "
            "(source, github_account_id, status, started_at, fetched_count, saved_count, failed_count) "
            "VALUES (%s, %s, %s, now(), 0, 0, 0) RETURNING id",
            (GITHUB, account_id, repository.RUNNING),
        )
        run_id = cur.fetchone()[0]
    conn.commit()
    return run_id


def save_account(
    conn, run_id, account, user, raw_items, repositories, seen_repo_ids, contributions, profile_technology_ids, counts
):
    with conn.cursor() as cur:
        cur.execute("UPDATE profiles SET updated_at = now() WHERE user_id = %s", (account["user_id"],))
        _update_account(cur, account, user)
        _save_raw_items(cur, run_id, account["id"], raw_items)
        _save_repositories(cur, account["id"], repositories, seen_repo_ids)
        _save_contributions(cur, account["id"], contributions)
        _add_profile_technologies(cur, account["user_id"], profile_technology_ids)
    repository.finish_run(conn, run_id, repository.SUCCEEDED, *counts)


def _update_account(cur, account, user):
    try:
        cur.execute(
            "UPDATE github_accounts SET login = %s, github_user_id = %s, "
            "last_synced_at = now(), updated_at = now() "
            "WHERE id = %s AND deleted_at IS NULL AND consented_at = %s",
            (user["login"], user["id"], account["id"], account["consented_at"]),
        )
    except Exception as error:
        if getattr(error, "pgcode", None) == UNIQUE_VIOLATION:
            raise AccountTaken(account["id"]) from error
        raise
    if cur.rowcount == 0:
        raise AccountChanged(account["id"])


def _save_raw_items(cur, run_id, account_id, raw_items):
    _insert_many(
        cur,
        "INSERT INTO github_raw_items "
        "(github_account_id, resource, external_key, payload, collection_run_id, collected_at) VALUES %s "
        "ON CONFLICT (github_account_id, resource, external_key) DO UPDATE SET "
        "payload = EXCLUDED.payload, collected_at = EXCLUDED.collected_at, "
        "collection_run_id = EXCLUDED.collection_run_id",
        [
            (account_id, resource, external_key, json.dumps(payload, ensure_ascii=False), run_id)
            for (resource, external_key), payload in raw_items.items()
        ],
        "(%s, %s, %s, %s::jsonb, %s, now())",
    )


def _save_repositories(cur, account_id, repositories, seen_repo_ids):
    columns = ", ".join(REPOSITORY_COLUMNS)
    updates = ", ".join(f"{name} = EXCLUDED.{name}" for name in REPOSITORY_COLUMNS[1:])
    _insert_many(
        cur,
        f"INSERT INTO github_repositories (github_account_id, {columns}) VALUES %s "
        f"ON CONFLICT (github_account_id, github_repo_id) DO UPDATE SET {updates}, "
        "deleted_at = NULL, updated_at = now()",
        [(account_id, *[item[name] for name in REPOSITORY_COLUMNS]) for item in repositories],
        "(%s, %s, %s, %s, %s, %s::text[], %s, %s, %s, %s)",
    )
    cur.execute(
        "UPDATE github_repositories SET deleted_at = now(), updated_at = now() "
        "WHERE github_account_id = %s AND deleted_at IS NULL AND github_repo_id <> ALL(%s::bigint[])",
        (account_id, list(seen_repo_ids)),
    )
    saved_ids = [item["github_repo_id"] for item in repositories]
    cur.execute(
        "DELETE FROM github_repository_technologies t USING github_repositories r "
        "WHERE r.id = t.repository_id AND r.github_account_id = %s AND r.github_repo_id = ANY(%s::bigint[])",
        (account_id, saved_ids),
    )
    _insert_many(
        cur,
        "INSERT INTO github_repository_technologies (repository_id, technology_id) "
        "SELECT r.id, v.technology_id FROM (VALUES %s) AS v (github_account_id, github_repo_id, technology_id) "
        "JOIN github_repositories r "
        "ON r.github_account_id = v.github_account_id AND r.github_repo_id = v.github_repo_id",
        [
            (account_id, item["github_repo_id"], technology_id)
            for item in repositories
            for technology_id in item["technology_ids"]
        ],
        "(%s::uuid, %s::bigint, %s::uuid)",
    )


def _save_contributions(cur, account_id, contributions):
    _insert_many(
        cur,
        "INSERT INTO github_daily_contributions "
        "(github_account_id, contributed_on, contribution_count, collected_at) VALUES %s "
        "ON CONFLICT (github_account_id, contributed_on) DO UPDATE SET "
        "contribution_count = EXCLUDED.contribution_count, collected_at = EXCLUDED.collected_at",
        [(account_id, contributed_on, count) for contributed_on, count in contributions.items()],
        "(%s, %s, %s, now())",
    )


def _add_profile_technologies(cur, user_id, technology_ids):
    _insert_many(
        cur,
        "INSERT INTO profile_technologies (profile_id, technology_id) "
        "SELECT p.id, v.technology_id FROM (VALUES %s) AS v (user_id, technology_id) "
        "JOIN profiles p ON p.user_id = v.user_id "
        "ON CONFLICT (profile_id, technology_id) DO NOTHING",
        [(user_id, technology_id) for technology_id in technology_ids],
        "(%s::uuid, %s::uuid)",
    )


def _insert_many(cur, sql, rows, template):
    if not rows:
        return
    from psycopg2.extras import execute_values

    execute_values(cur, sql, rows, template=template, page_size=500)
