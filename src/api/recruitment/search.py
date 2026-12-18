import http.client
import json
import os
import urllib.request
from datetime import datetime

from django.utils import timezone

from common.exceptions import ApiError
from recruitment.models import RecruitmentPost

INDEX = "recruitment_posts"
TIMEOUT_SECONDS = 5
CHOICE_LIMIT = 100
KEYWORD_FIELDS = ["title^3", "description"]
LIST_FIELDS = [
    "id",
    "kind",
    "title",
    "status",
    "roles",
    "technologies",
    "author",
    "contest_id",
    "contest_title",
    "contest_url",
    "external_url",
    "created_at",
]
LATEST = [{"created_at": {"order": "desc", "missing": "_last"}}, {"id": "asc"}]
OLDEST = [{"created_at": {"order": "asc", "missing": "_last"}}, {"id": "asc"}]
SORTS = {"latest": LATEST, "oldest": OLDEST, "relevance": [{"_score": "desc"}, *LATEST]}


def build_query(
    keyword=None,
    technology_ids=None,
    role=None,
    status=RecruitmentPost.Status.OPEN.value,
    contest_id=None,
    sort="latest",
    page=1,
    size=20,
):
    filters = [{"term": {"status": status}}]
    if role:
        filters.append({"term": {"roles": role}})
    if technology_ids:
        filters.append({"terms": {"technology_ids": [str(item) for item in technology_ids]}})
    if contest_id:
        filters.append({"term": {"contest_id": str(contest_id)}})
    if keyword:
        must = {"multi_match": {"query": keyword, "fields": KEYWORD_FIELDS}}
    else:
        must = {"match_all": {}}
    return {
        "from": (page - 1) * size,
        "size": size,
        "track_total_hits": True,
        "_source": LIST_FIELDS,
        "query": {"bool": {"must": [must], "filter": filters}},
        "sort": SORTS[sort],
    }


def to_item(source):
    item = {name: source.get(name) for name in LIST_FIELDS}
    item["roles"] = source.get("roles") or []
    item["technologies"] = source.get("technologies") or []
    item["created_at"] = _to_seoul(source.get("created_at"))
    return item


def _to_seoul(value):
    if not value:
        return None
    return timezone.localtime(datetime.fromisoformat(value)).isoformat()


def search(body):
    request = urllib.request.Request(
        os.environ["ELASTICSEARCH_URL"].rstrip("/") + f"/{INDEX}/_search",
        data=json.dumps(body, ensure_ascii=False).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            return json.loads(response.read())
    except (OSError, http.client.HTTPException, json.JSONDecodeError) as error:
        raise ApiError("SEARCH_UNAVAILABLE", "검색을 잠시 사용할 수 없습니다.", 503) from error


def list_post_roles():
    body = {"size": 0, "aggs": {"roles": {"terms": {"field": "roles", "size": CHOICE_LIMIT}}}}
    return [bucket["key"] for bucket in search(body)["aggregations"]["roles"]["buckets"]]


def search_posts(**params):
    hits = search(build_query(**params))["hits"]
    return [to_item(hit["_source"]) for hit in hits["hits"]], hits["total"]["value"]
