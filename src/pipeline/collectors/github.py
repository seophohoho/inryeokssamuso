import http.client
import json
import os
import urllib.error
import urllib.parse
import urllib.request

API_URL = "https://api.github.com"
USER_AGENT = "team-matching-collector"
TIMEOUT_SECONDS = 10
PAGE_SIZE = 100
USER_FIELDS = ("id", "login")
REPOSITORY_FIELDS = (
    "id",
    "name",
    "description",
    "language",
    "topics",
    "html_url",
    "pushed_at",
    "fork",
    "archived",
)
CALENDAR_QUERY = (
    "query($login: String!) { user(login: $login) { contributionsCollection { "
    "contributionCalendar { weeks { contributionDays { date contributionCount } } } } } }"
)


class GithubError(Exception):
    pass


class AccountNotFound(GithubError):
    pass


class CredentialRejected(GithubError):
    pass


class RateLimited(GithubError):
    pass


class RequestRejected(GithubError):
    pass


class Unavailable(GithubError):
    pass


def fetch_user(login, github_user_id=None):
    if github_user_id is None:
        path = f"/users/{urllib.parse.quote(login, safe='')}"
    else:
        path = f"/user/{github_user_id}"
    payload = _send(path)
    if not isinstance(payload, dict):
        raise Unavailable("사용자 응답의 형식이 다릅니다.")
    if payload.get("type") != "User" or not isinstance(payload.get("id"), int) or not payload.get("login"):
        raise AccountNotFound("개인 계정이 아닙니다.")
    return _pick(payload, USER_FIELDS)


def fetch_repositories(login):
    path = f"/users/{urllib.parse.quote(login, safe='')}/repos"
    repositories = []
    page = 1
    while True:
        items = _send(f"{path}?per_page={PAGE_SIZE}&page={page}")
        if not isinstance(items, list) or not all(isinstance(item, dict) for item in items):
            raise Unavailable("저장소 응답의 형식이 다릅니다.")
        repositories.extend(_pick(item, REPOSITORY_FIELDS) for item in items if not item.get("private"))
        if len(items) < PAGE_SIZE:
            return repositories
        page += 1


def fetch_calendar(login):
    payload = _send("/graphql", {"query": CALENDAR_QUERY, "variables": {"login": login}})
    if not isinstance(payload, dict):
        raise Unavailable("잔디 응답의 형식이 다릅니다.")
    if payload.get("errors"):
        raise _graphql_error(payload["errors"])
    try:
        user = payload["data"]["user"]
        if user is None:
            raise AccountNotFound("잔디를 찾을 수 없는 계정입니다.")
        weeks = user["contributionsCollection"]["contributionCalendar"]["weeks"]
        return {"weeks": weeks}
    except (KeyError, TypeError) as error:
        raise Unavailable("잔디 응답의 형식이 다릅니다.") from error


def _pick(payload, fields):
    return {field: payload.get(field) for field in fields}


def _send(path, body=None):
    token = os.environ.get("GITHUB_TOKEN", "")
    if not token:
        raise CredentialRejected("GITHUB_TOKEN이 비어 있습니다.")
    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {token}",
        "User-Agent": USER_AGENT,
        "X-GitHub-Api-Version": "2022-11-28",
    }
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(API_URL + path, data=data, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            return json.loads(response.read())
    except urllib.error.HTTPError as error:
        raise _http_error(error) from error
    except (OSError, http.client.HTTPException, ValueError) as error:
        raise Unavailable(type(error).__name__) from error


def _http_error(error):
    if error.code == 401:
        return CredentialRejected("토큰이 거부됐습니다.")
    if error.code == 404:
        return AccountNotFound("계정이 없습니다.")
    if error.code == 429:
        return RateLimited("호출 한도가 찼습니다.")
    if error.code == 403:
        if error.headers.get("X-RateLimit-Remaining") == "0" or error.headers.get("Retry-After"):
            return RateLimited("호출 한도가 찼습니다.")
        return RequestRejected("권한이 없습니다.")
    if error.code < 500:
        return RequestRejected(f"HTTP {error.code}")
    return Unavailable(f"HTTP {error.code}")


def _graphql_error(errors):
    types = {item.get("type") for item in errors if isinstance(item, dict)}
    if types & {"RATE_LIMITED", "RATE_LIMIT"}:
        return RateLimited("호출 한도가 찼습니다.")
    if "NOT_FOUND" in types:
        return AccountNotFound("계정이 없습니다.")
    if types & {"FORBIDDEN", "INSUFFICIENT_SCOPES"}:
        return RequestRejected("권한이 없습니다.")
    return Unavailable("잔디 응답에 오류가 있습니다.")
