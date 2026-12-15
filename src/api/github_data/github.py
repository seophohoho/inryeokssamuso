import json
import urllib.error
import urllib.parse
import urllib.request

from django.conf import settings

REQUEST_TIMEOUT_SECONDS = 5
USER_URL = "https://api.github.com/users/"


class GithubError(Exception):
    pass


class GithubUserNotFound(GithubError):
    pass


class GithubUnavailable(GithubError):
    pass


def fetch_user(login):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "team-matching-api",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if settings.GITHUB_TOKEN:
        headers["Authorization"] = f"Bearer {settings.GITHUB_TOKEN}"
    request = urllib.request.Request(USER_URL + urllib.parse.quote(login, safe=""), headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT_SECONDS) as response:
            payload = json.loads(response.read())
    except urllib.error.HTTPError as error:
        if error.code == 404:
            raise GithubUserNotFound(login) from error
        raise GithubUnavailable(str(error.code)) from error
    except (urllib.error.URLError, OSError, ValueError) as error:
        raise GithubUnavailable(str(error)) from error
    if payload.get("type") != "User" or not isinstance(payload.get("id"), int) or not payload.get("login"):
        raise GithubUserNotFound(login)
    return {"github_user_id": payload["id"], "login": payload["login"]}
