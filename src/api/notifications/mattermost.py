import http.client
import json
import urllib.error
import urllib.request

from django.conf import settings

REQUEST_TIMEOUT_SECONDS = 5
UNKNOWN_TARGET_STATUSES = {400, 404}


class MattermostError(Exception):
    pass


class MattermostUserNotFound(MattermostError):
    pass


class MattermostUnavailable(MattermostError):
    pass


def send_direct_message(username, text):
    url = settings.MATTERMOST_WEBHOOK_URL
    if not url.startswith(("http://", "https://")):
        raise MattermostUnavailable("webhook url is not configured")
    body = json.dumps({"channel": f"@{username}", "text": text}).encode()
    request = urllib.request.Request(
        url, data=body, headers={"Content-Type": "application/json"}, method="POST"
    )
    try:
        with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT_SECONDS):
            return
    except urllib.error.HTTPError as error:
        if error.code in UNKNOWN_TARGET_STATUSES:
            raise MattermostUserNotFound(str(error.code)) from error
        raise MattermostUnavailable(str(error.code)) from error
    except http.client.HTTPException as error:
        raise MattermostUnavailable(type(error).__name__) from error
    except (urllib.error.URLError, OSError) as error:
        raise MattermostUnavailable(str(error)) from error
