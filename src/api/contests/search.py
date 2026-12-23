import json
import os
import urllib.error
import urllib.request
from datetime import datetime, timezone

from django.utils import timezone as django_timezone

from common.exceptions import ApiError
from technologies import selectors as technology_selectors

INDEX = "contests"
TIMEOUT_SECONDS = 5
MAX_RESULT_WINDOW = 10000
KEYWORD_FIELDS = ["source_title^3", "summary^2", "source_description", "field_raw", "prize"]
LIST_FIELDS = [
    "id",
    "source_title",
    "kind",
    "summary",
    "organizer",
    "apply_starts_on",
    "apply_ends_on",
    "technologies",
    "eligibility",
    "field",
    "region",
    "source_published_at",
]
DEADLINE_SCRIPT = (
    "if (doc['apply_ends_on'].size() == 0) { return 2; } "
    "return doc['apply_ends_on'].value.toInstant().toEpochMilli() < params.today ? 1 : 0;"
)


def build_query(
    keyword=None,
    kind=None,
    technology_ids=None,
    eligibility=None,
    field=None,
    region=None,
    dev_only=True,
    open_only=False,
    sort="latest",
    page=1,
    size=20,
    today=None,
):
    today = today or django_timezone.localdate()
    filters = []
    if dev_only:
        filters.append({"term": {"is_dev_related": True}})
    if kind:
        filters.append({"term": {"kind": kind}})
    if technology_ids:
        filters.append({"terms": {"technology_ids": [str(item) for item in technology_ids]}})
    if eligibility:
        filters.append({"term": {"eligibility": eligibility}})
    if field:
        filters.append({"term": {"field": field}})
    if region:
        filters.append({"term": {"region": region}})
    if open_only:
        filters.append(
            {
                "bool": {
                    "should": [
                        {"range": {"apply_ends_on": {"gte": today.isoformat()}}},
                        {"bool": {"must_not": {"exists": {"field": "apply_ends_on"}}}},
                    ],
                    "minimum_should_match": 1,
                }
            }
        )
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
        "sort": _sort(sort, today),
    }


def _sort(sort, today):
    if sort == "deadline":
        today_millis = int(
            datetime(today.year, today.month, today.day, tzinfo=timezone.utc).timestamp() * 1000
        )
        return [
            {
                "_script": {
                    "type": "number",
                    "order": "asc",
                    "script": {"lang": "painless", "source": DEADLINE_SCRIPT, "params": {"today": today_millis}},
                }
            },
            {"apply_ends_on": {"order": "asc", "missing": "_last"}},
            {"id": "asc"},
        ]
    return [{"source_published_at": {"order": "desc", "missing": "_last"}}, {"id": "asc"}]


def to_item(source):
    item = {name: source.get(name) for name in LIST_FIELDS}
    item["technologies"] = technology_selectors.from_document(source.get("technologies"))
    item["eligibility"] = source.get("eligibility") or []
    item["field"] = source.get("field") or []
    item["source_published_at"] = _to_seoul(source.get("source_published_at"))
    return item


def _to_seoul(value):
    if not value:
        return None
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return parsed.astimezone(django_timezone.get_current_timezone()).isoformat()


def search(body):
    url = os.environ["ELASTICSEARCH_URL"].rstrip("/") + f"/{INDEX}/_search"
    request = urllib.request.Request(
        url,
        data=json.dumps(body, ensure_ascii=False).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            return json.loads(response.read())
    except (urllib.error.URLError, TimeoutError, ConnectionError, json.JSONDecodeError, OSError):
        raise ApiError("SEARCH_UNAVAILABLE", "검색을 잠시 사용할 수 없습니다.", 503)


def search_contests(**params):
    result = search(build_query(**params))
    hits = result["hits"]
    return [to_item(hit["_source"]) for hit in hits["hits"]], hits["total"]["value"]
