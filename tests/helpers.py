import json
import os
import urllib.error
import urllib.parse
import urllib.request
from io import StringIO

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.core.management import call_command

API_URL = "http://localhost:8000/api/v1"
VIEWER_LOGIN_ID = "seed_bulk_0001"
TIMEOUT_SECONDS = 10


def issue_token(login_id=VIEWER_LOGIN_ID):
    out = StringIO()
    call_command("issue_dev_token", login_id, stdout=out)
    return out.getvalue().strip()


def read_json(url, headers=None):
    request = urllib.request.Request(url, headers=headers or {})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            return response.status, json.load(response)
    except urllib.error.HTTPError as error:
        return error.code, json.load(error)


def api_get(path, token=None, **params):
    url = API_URL + path
    if params:
        url += "?" + urllib.parse.urlencode(params)
    headers = {"X-Client-Mode": "METAVERSE"}
    if token:
        headers["Cookie"] = f"access_token={token}"
    return read_json(url, headers)
