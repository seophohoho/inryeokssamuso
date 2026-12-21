import base64
import json
import urllib.error
import urllib.parse
import urllib.request

from django.conf import settings

REQUEST_TIMEOUT_SECONDS = 5
AUTHORIZE_URL = "https://github.com/login/oauth/authorize"
TOKEN_URL = "https://github.com/login/oauth/access_token"
USER_URL = "https://api.github.com/user"
GRANT_URL = "https://api.github.com/applications/{client_id}/grant"
HEADERS = {"User-Agent": "team-matching-api", "X-GitHub-Api-Version": "2022-11-28"}
API_ACCEPT = "application/vnd.github+json"


class OAuthError(Exception):
    pass


class OAuthRejected(OAuthError):
    pass


class OAuthUnavailable(OAuthError):
    pass


def is_configured():
    return all(
        (
            settings.GITHUB_OAUTH_CLIENT_ID,
            settings.GITHUB_OAUTH_CLIENT_SECRET,
            settings.GITHUB_OAUTH_REDIRECT_URI,
            settings.GITHUB_TOKEN_ENCRYPTION_KEY,
        )
    )


def authorize_url(state):
    query = urllib.parse.urlencode(
        {
            "client_id": settings.GITHUB_OAUTH_CLIENT_ID,
            "redirect_uri": settings.GITHUB_OAUTH_REDIRECT_URI,
            "state": state,
            "prompt": "select_account",
        }
    )
    return f"{AUTHORIZE_URL}?{query}"


def exchange_code(code):
    body = urllib.parse.urlencode(
        {
            "client_id": settings.GITHUB_OAUTH_CLIENT_ID,
            "client_secret": settings.GITHUB_OAUTH_CLIENT_SECRET,
            "redirect_uri": settings.GITHUB_OAUTH_REDIRECT_URI,
            "code": code,
        }
    ).encode()
    payload = _send(urllib.request.Request(TOKEN_URL, data=body, headers={**HEADERS, "Accept": "application/json"}))
    token = payload.get("access_token")
    if not token:
        raise OAuthRejected(payload.get("error", "no token"))
    return token


def fetch_viewer(token):
    headers = {**HEADERS, "Accept": API_ACCEPT, "Authorization": f"Bearer {token}"}
    payload = _send(urllib.request.Request(USER_URL, headers=headers))
    if not isinstance(payload.get("id"), int) or not payload.get("login"):
        raise OAuthRejected("no user")
    return {"github_user_id": payload["id"], "login": payload["login"]}


def revoke_grant(token):
    client = f"{settings.GITHUB_OAUTH_CLIENT_ID}:{settings.GITHUB_OAUTH_CLIENT_SECRET}"
    headers = {
        **HEADERS,
        "Accept": API_ACCEPT,
        "Authorization": f"Basic {base64.b64encode(client.encode()).decode()}",
        "Content-Type": "application/json",
    }
    url = GRANT_URL.format(client_id=settings.GITHUB_OAUTH_CLIENT_ID)
    body = json.dumps({"access_token": token}).encode()
    _send(urllib.request.Request(url, data=body, headers=headers, method="DELETE"))


def _send(request):
    try:
        with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT_SECONDS) as response:
            body = response.read()
        return json.loads(body) if body else {}
    except urllib.error.HTTPError as error:
        raise OAuthUnavailable(str(error.code)) from error
    except (urllib.error.URLError, OSError, ValueError) as error:
        raise OAuthUnavailable(str(error)) from error
