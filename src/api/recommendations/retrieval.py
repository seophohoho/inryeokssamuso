from django.utils import timezone

from common import search
from contests import search as contest_search
from profiles import student_search
from recommendations import ai
from recruitment import search as post_search

CANDIDATE_FACTOR = 4
MIN_CANDIDATES = 20
NUM_CANDIDATES = 100
STUDENT_FIELDS = [*student_search.LIST_FIELDS, "technology_ids", "introduction", "projects", "github_repositories"]
POST_FIELDS = [*post_search.LIST_FIELDS, "technology_ids", "description"]
CONTEST_FIELDS = [*contest_search.LIST_FIELDS, "technology_ids", "source_url"]


def _knn(index, vector, fields, bool_query, size):
    pool = max(size * CANDIDATE_FACTOR, MIN_CANDIDATES)
    body = {
        "size": pool,
        "_source": fields,
        "knn": {
            "field": "embedding",
            "query_vector": vector,
            "k": pool,
            "num_candidates": max(NUM_CANDIDATES, pool),
            "filter": {"bool": bool_query},
        },
    }
    hits = search.search(index, body, ai.bounded(search.TIMEOUT_SECONDS))["hits"]["hits"]
    return [{"similarity": hit["_score"], "source": hit["_source"]} for hit in hits]


def _student_query(requester_id, roles=None, technology_ids=None, exclude_ids=None):
    filters = [{"term": {"participation_status": "SEEKING"}}]
    if roles:
        filters.append({"terms": {"desired_roles": list(roles)}})
    filters.extend({"term": {"technology_ids": str(item)}} for item in technology_ids or [])
    excluded = [str(requester_id), *(str(item) for item in exclude_ids or [])]
    return {"filter": filters, "must_not": [{"terms": {"user_id": excluded}}]}


def find_students(vector, requester_id, size, roles=None, technology_ids=None, exclude_ids=None):
    bool_query = _student_query(requester_id, roles, technology_ids, exclude_ids)
    return _knn(student_search.INDEX, vector, STUDENT_FIELDS, bool_query, size)


def find_students_without_vector(requester_id, size, roles=None, technology_ids=None):
    bool_query = _student_query(requester_id, roles, technology_ids)
    bool_query["must_not"].append({"exists": {"field": "embedding"}})
    body = {
        "size": size,
        "_source": STUDENT_FIELDS,
        "query": {"bool": bool_query},
        "sort": [{"updated_at": "desc"}, {"user_id": "asc"}],
    }
    hits = search.search(student_search.INDEX, body, ai.bounded(search.TIMEOUT_SECONDS))["hits"]["hits"]
    return [{"similarity": 0.0, "source": hit["_source"]} for hit in hits]


def find_posts(vector, requester_id, size):
    bool_query = {
        "filter": [{"term": {"status": "OPEN"}}],
        "must_not": [{"term": {"author.user_id": str(requester_id)}}],
    }
    return _knn(post_search.INDEX, vector, POST_FIELDS, bool_query, size)


def find_contests(vector, size, today=None):
    today = today or timezone.localdate()
    bool_query = {
        "filter": [
            {"term": {"is_dev_related": True}},
            {
                "bool": {
                    "should": [
                        {"range": {"apply_ends_on": {"gte": today.isoformat()}}},
                        {"bool": {"must_not": {"exists": {"field": "apply_ends_on"}}}},
                    ],
                    "minimum_should_match": 1,
                }
            },
        ]
    }
    return _knn(contest_search.INDEX, vector, CONTEST_FIELDS, bool_query, size)


def load_sources(index, id_field, ids, fields):
    if not ids:
        return {}
    body = {"size": len(ids), "_source": fields, "query": {"terms": {id_field: [str(item) for item in ids]}}}
    hits = search.search(index, body, ai.bounded(search.TIMEOUT_SECONDS))["hits"]["hits"]
    return {hit["_source"][id_field]: hit["_source"] for hit in hits}
