import re
from datetime import date
from email.utils import parsedate_to_datetime

SEGMENT_SEPARATOR = " · "
ORGANIZER_PREFIX = "주최 "
APPLY_PREFIX = "접수 "
DATE_RANGE = re.compile(r"(\d{4})\.(\d{2})\.(\d{2})\s*~\s*(\d{4})\.(\d{2})\.(\d{2})")
TRAILING_NOTE = re.compile(r"\s*[(\[（][^)\]）]*[~～][^)\]）]*[)\]）]\s*$")
NOISE = re.compile(r"[^0-9a-z가-힣]+")


def parse_description(description):
    result = {"organizer": None, "apply_starts_on": None, "apply_ends_on": None}
    if not description:
        return result
    for segment in description.split(SEGMENT_SEPARATOR):
        segment = segment.strip()
        if segment.startswith(ORGANIZER_PREFIX):
            result["organizer"] = segment[len(ORGANIZER_PREFIX):].strip() or None
        elif segment.startswith(APPLY_PREFIX):
            match = DATE_RANGE.search(segment)
            if match:
                result["apply_starts_on"] = _to_date(*match.group(1, 2, 3))
                result["apply_ends_on"] = _to_date(*match.group(4, 5, 6))
    return result


def parse_published_at(value):
    if not value:
        return None
    try:
        return parsedate_to_datetime(value)
    except (TypeError, ValueError):
        return None


def normalize_title(title):
    title = TRAILING_NOTE.sub("", title or "")
    return NOISE.sub("", title.lower())


def dedup_key(title, apply_starts_on, apply_ends_on):
    return (normalize_title(title), apply_starts_on, apply_ends_on)


def _to_date(year, month, day):
    try:
        return date(int(year), int(month), int(day))
    except ValueError:
        return None
