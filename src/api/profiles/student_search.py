from accounts.models import NAMELESS_NICKNAME
from common import search
from technologies import selectors as technology_selectors

INDEX = "students"
KEYWORD_FIELDS = ["nickname^3", "projects.title^2", "introduction^2", "projects.description"]
LIST_FIELDS = [
    "user_id",
    "nickname",
    "participation_status",
    "campus",
    "cohort",
    "class_no",
    "desired_roles",
    "interest_domains",
    "technologies",
]
ARRAY_FIELDS = ("desired_roles", "interest_domains")


def build_query(
    *,
    viewer_id,
    keyword=None,
    technology_ids=None,
    participation_status=None,
    desired_role=None,
    interest_domain=None,
    campus=None,
    cohort=None,
    class_no=None,
    sort=None,
    page=1,
    size=20,
):
    terms = {
        "participation_status": participation_status,
        "desired_roles": desired_role,
        "interest_domains": interest_domain,
        "campus": campus,
        "cohort": cohort,
        "class_no": class_no,
    }
    filters = [{"term": {field: value}} for field, value in terms.items() if value not in (None, "")]
    if technology_ids:
        filters.append({"terms": {"technology_ids": [str(item) for item in technology_ids]}})
    if keyword:
        must = {
            "multi_match": {
                "query": keyword,
                "fields": KEYWORD_FIELDS,
                "type": "cross_fields",
                "operator": "and",
            }
        }
    else:
        must = {"match_all": {}}
    return {
        "from": (page - 1) * size,
        "size": size,
        "track_total_hits": True,
        "_source": LIST_FIELDS,
        "query": {
            "bool": {
                "must": [must],
                "filter": filters,
                "must_not": [{"term": {"user_id": str(viewer_id)}}],
            }
        },
        "sort": _sort(sort or ("relevance" if keyword else "latest")),
    }


def _sort(sort):
    latest = [{"updated_at": "desc"}, {"user_id": "asc"}]
    if sort == "relevance":
        return [{"_score": "desc"}, *latest]
    return latest


def to_item(source):
    item = {name: source.get(name) for name in LIST_FIELDS}
    item["nickname"] = item["nickname"] or NAMELESS_NICKNAME
    for name in ARRAY_FIELDS:
        item[name] = item[name] or []
    item["technologies"] = technology_selectors.from_document(source.get("technologies"))
    return item


def search_students(**params):
    hits = search.search(INDEX, build_query(**params))["hits"]
    return [to_item(hit["_source"]) for hit in hits["hits"]], hits["total"]["value"]
