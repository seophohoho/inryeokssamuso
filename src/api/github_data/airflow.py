import http.client
import json
import logging
import urllib.error
import urllib.request

from django.conf import settings

logger = logging.getLogger(__name__)
REQUEST_TIMEOUT_SECONDS = 5
DAG_RUNS_PATH = "/api/v2/dags/github_collection/dagRuns"


def request_collection(account_id):
    if not settings.AIRFLOW_API_URL:
        logger.warning("AIRFLOW_API_URL이 없어 수집을 요청하지 못했습니다.")
        return False
    try:
        token = _send("/auth/token")["access_token"]
        _send(
            DAG_RUNS_PATH,
            body={"logical_date": None, "conf": {"github_account_id": str(account_id)}},
            token=token,
        )
    except (OSError, http.client.HTTPException, ValueError, KeyError, TypeError) as error:
        logger.warning("수집 요청에 실패해 다음 정기 수집으로 미룹니다: %s", type(error).__name__)
        return False
    return True


def _send(path, body=None, token=None):
    headers = {"Accept": "application/json"}
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    if token is not None:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(settings.AIRFLOW_API_URL.rstrip("/") + path, data=data, headers=headers)
    with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT_SECONDS) as response:
        return json.loads(response.read())
