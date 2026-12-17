from indexers.repository import to_iso, to_millis
from indexers.sync import IndexSpec
from indexers.sync import sync as sync_index

WITHDRAWN_NICKNAME = "탈퇴한 사용자"

VERSION_QUERY = "SELECT id::text, updated_at FROM recruitment_posts WHERE deleted_at IS NULL"

DOCUMENT_QUERY = (
    "SELECT p.id::text, p.title, p.description, p.status, p.headcount, "
    "("
    "SELECT count(*) FROM ("
    "SELECT jr.applicant_id FROM join_requests jr WHERE jr.post_id = p.id AND jr.status = 'ACCEPTED' "
    "UNION "
    "SELECT jp.invitee_id FROM join_proposals jp WHERE jp.post_id = p.id AND jp.status = 'ACCEPTED'"
    ") members"
    "), "
    "p.roles, p.author_id::text, u.nickname, u.deleted_at IS NOT NULL, "
    "p.contest_id::text, c.source_title, p.created_at, p.updated_at, "
    "COALESCE(("
    "SELECT json_agg(json_build_object('id', t.id, 'name', t.name) ORDER BY t.name) "
    "FROM recruitment_post_technologies rt "
    "JOIN technologies t ON t.id = rt.technology_id "
    "WHERE rt.post_id = p.id"
    "), '[]'::json) "
    "FROM recruitment_posts p "
    "JOIN users u ON u.id = p.author_id "
    "LEFT JOIN contests c ON c.id = p.contest_id "
    "WHERE p.deleted_at IS NULL AND p.id = ANY(%s::uuid[])"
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
    technologies = row[14]
    return {
        "id": row[0],
        "title": row[1],
        "description": row[2],
        "status": row[3],
        "headcount": row[4],
        "accepted_count": row[5],
        "roles": row[6],
        "author": {"user_id": row[7], "nickname": WITHDRAWN_NICKNAME if row[9] else row[8]},
        "contest_id": row[10],
        "contest_title": row[11],
        "created_at": to_iso(row[12]),
        "updated_at": to_iso(row[13]),
        "technology_ids": [item["id"] for item in technologies],
        "technologies": technologies,
    }


SPEC = IndexSpec(
    index="recruitment_posts",
    id_field="id",
    load_versions=load_versions,
    load_documents=load_documents,
    build_text=None,
    text_version=1,
)


def sync(conn):
    return sync_index(conn, SPEC)
