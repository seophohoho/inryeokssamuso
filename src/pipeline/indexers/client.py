import json
import os
import urllib.error
import urllib.request


class ElasticsearchError(Exception):
    pass


def _url(path):
    return os.environ["ELASTICSEARCH_URL"].rstrip("/") + path


def _send(method, path, body=None, ndjson=False, timeout=30):
    data = None
    headers = {}
    if body is not None:
        if ndjson:
            lines = [json.dumps(line, ensure_ascii=False) for line in body]
            data = ("\n".join(lines) + "\n").encode()
            headers["Content-Type"] = "application/x-ndjson"
        else:
            data = json.dumps(body, ensure_ascii=False).encode()
            headers["Content-Type"] = "application/json"
    request = urllib.request.Request(_url(path), data=data, method=method, headers=headers)
    with urllib.request.urlopen(request, timeout=timeout) as response:
        raw = response.read()
    return json.loads(raw) if raw else {}


def index_exists(index):
    try:
        _send("HEAD", f"/{index}")
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return False
        raise
    return True


def search_versions(index, page_size=1000):
    versions = {}
    after = None
    while True:
        body = {
            "size": page_size,
            "_source": False,
            "docvalue_fields": [{"field": "updated_at", "format": "epoch_millis"}],
            "sort": [{"id": "asc"}],
            "query": {"match_all": {}},
        }
        if after is not None:
            body["search_after"] = after
        hits = _send("POST", f"/{index}/_search", body)["hits"]["hits"]
        for hit in hits:
            values = hit.get("fields", {}).get("updated_at")
            versions[hit["_id"]] = int(values[0]) if values else None
        if len(hits) < page_size:
            return versions
        after = hits[-1]["sort"]


def search_states(index, id_field, page_size=1000):
    states = {}
    after = None
    while True:
        body = {
            "size": page_size,
            "_source": False,
            "docvalue_fields": [
                {"field": "updated_at", "format": "epoch_millis"},
                {"field": "embedding_hash"},
            ],
            "sort": [{id_field: "asc"}],
            "query": {"match_all": {}},
        }
        if after is not None:
            body["search_after"] = after
        hits = _send("POST", f"/{index}/_search", body)["hits"]["hits"]
        for hit in hits:
            fields = hit.get("fields", {})
            versions = fields.get("updated_at")
            hashes = fields.get("embedding_hash")
            states[hit["_id"]] = {
                "version": int(versions[0]) if versions else None,
                "embedding_hash": hashes[0] if hashes else None,
            }
        if len(hits) < page_size:
            return states
        after = hits[-1]["sort"]


def search_missing_embedding(index, filters=None, page_size=1000):
    ids = []
    after = None
    while True:
        body = {
            "size": page_size,
            "_source": False,
            "sort": [{"id": "asc"}],
            "query": {"bool": {"filter": list(filters or []), "must_not": [{"exists": {"field": "embedding"}}]}},
        }
        if after is not None:
            body["search_after"] = after
        hits = _send("POST", f"/{index}/_search", body)["hits"]["hits"]
        ids.extend(hit["_id"] for hit in hits)
        if len(hits) < page_size:
            return ids
        after = hits[-1]["sort"]


def bulk(actions, chunk_size=500):
    failures = []
    for start in range(0, len(actions), chunk_size):
        chunk = actions[start:start + chunk_size]
        lines = []
        for action in chunk:
            lines.extend(action)
        response = _send("POST", "/_bulk", lines, ndjson=True, timeout=120)
        for item in response["items"]:
            operation, result = next(iter(item.items()))
            status = result.get("status", 500)
            if status >= 300 and not (operation == "delete" and status == 404):
                failures.append(
                    {
                        "id": result.get("_id"),
                        "status": status,
                        "reason": (result.get("error") or {}).get("type"),
                    }
                )
    return failures
