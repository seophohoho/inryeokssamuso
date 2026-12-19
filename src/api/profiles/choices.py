import json
from functools import cache

from django.conf import settings


@cache
def _config():
    path = settings.SHARED_DIR / "config" / "choices.json"
    return json.loads(path.read_text(encoding="utf-8"))


def roles():
    return list(_config()["roles"])


def interest_domains():
    return list(_config()["interest_domains"])
