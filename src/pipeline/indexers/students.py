from indexers.embedding import MAX_CHARS
from indexers.repository import ALIASES, to_iso, to_millis
from indexers.sync import IndexSpec
from indexers.sync import sync as sync_index

VERSION_QUERY = (
    "SELECT p.user_id::text, p.updated_at "
    "FROM profiles p "
    "JOIN users u ON u.id = p.user_id "
    "WHERE u.deleted_at IS NULL"
)

DOCUMENT_QUERY = (
    "SELECT p.user_id::text, u.nickname, p.introduction, p.participation_status, "
    "p.campus, p.cohort, p.class_no, p.desired_roles, p.interest_domains, "
    "p.created_at, p.updated_at, "
    "COALESCE(("
    "SELECT json_agg(json_build_object('id', t.id, 'name', t.name, 'aliases', " + ALIASES + ") ORDER BY t.name) "
    "FROM profile_technologies pt "
    "JOIN technologies t ON t.id = pt.technology_id "
    "WHERE pt.profile_id = p.id"
    "), '[]'::json), "
    "COALESCE(("
    "SELECT json_agg(json_build_object("
    "'id', pp.id, 'title', pp.title, 'description', pp.description, 'role', pp.role, "
    "'url', pp.url, 'started_on', pp.started_on, 'ended_on', pp.ended_on"
    ") ORDER BY pp.created_at, pp.id) "
    "FROM profile_projects pp "
    "WHERE pp.profile_id = p.id AND pp.deleted_at IS NULL"
    "), '[]'::json), "
    "COALESCE(("
    "SELECT json_agg(json_build_object("
    "'id', r.id, 'name', r.name, 'description', r.description, "
    "'primary_language', r.primary_language, 'topics', r.topics, 'html_url', r.html_url"
    ") ORDER BY r.pushed_at DESC NULLS LAST, r.id) "
    "FROM github_accounts a "
    "JOIN github_repositories r ON r.github_account_id = a.id "
    "WHERE a.user_id = p.user_id AND a.deleted_at IS NULL AND r.deleted_at IS NULL"
    "), '[]'::json) "
    "FROM profiles p "
    "JOIN users u ON u.id = p.user_id "
    "WHERE u.deleted_at IS NULL AND p.user_id = ANY(%s::uuid[])"
)


def load_versions(conn):
    with conn.cursor() as cur:
        cur.execute(VERSION_QUERY)
        return {row[0]: to_millis(row[1]) for row in cur.fetchall()}


def load_documents(conn, ids):
    if not ids:
        return []
    with conn.cursor() as cur:
        cur.execute(DOCUMENT_QUERY, (list(ids),))
        return [build_document(row) for row in cur.fetchall()]


def build_document(row):
    technologies = row[11]
    return {
        "user_id": row[0],
        "nickname": row[1],
        "introduction": row[2],
        "participation_status": row[3],
        "campus": row[4],
        "cohort": row[5],
        "class_no": row[6],
        "desired_roles": row[7],
        "interest_domains": row[8],
        "created_at": to_iso(row[9]),
        "updated_at": to_iso(row[10]),
        "technology_ids": [item["id"] for item in technologies],
        "technologies": technologies,
        "projects": row[12],
        "github_repositories": row[13],
    }


def build_text(document):
    parts = [document.get("introduction")]
    for project in document.get("projects") or []:
        parts.extend([project.get("title"), project.get("description")])
    return "\n".join(part.strip() for part in parts if part and part.strip())[:MAX_CHARS]


SPEC = IndexSpec(
    index="students",
    id_field="user_id",
    load_versions=load_versions,
    load_documents=load_documents,
    build_text=build_text,
    text_version=1,
)


def sync(conn):
    return sync_index(conn, SPEC)
