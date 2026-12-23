import json
from functools import cache

from django.conf import settings


@cache
def _config():
    path = settings.SHARED_DIR / "config" / "affiliations.json"
    return json.loads(path.read_text(encoding="utf-8"))


def campus_codes():
    return [campus["campus_code"] for campus in _config()["campuses"]]


def cohorts():
    return list(_config()["cohorts"])


def classes():
    return list(_config()["classes"])


def campus_labels(code):
    return [campus["name"] for campus in _config()["campuses"] if campus["campus_code"] == code]
