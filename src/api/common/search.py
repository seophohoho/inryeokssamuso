import http.client
import json
import os
import urllib.error
import urllib.request

from common.exceptions import ApiError

TIMEOUT_SECONDS = 5


def search(index, body, timeout=TIMEOUT_SECONDS):
    url = os.environ["ELASTICSEARCH_URL"].rstrip("/") + f"/{index}/_search"
    request = urllib.request.Request(
        url,
        data=json.dumps(body, ensure_ascii=False).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read())
    except (OSError, http.client.HTTPException, ValueError) as error:
        raise ApiError("SEARCH_UNAVAILABLE", "검색을 잠시 사용할 수 없습니다.", 503) from error
