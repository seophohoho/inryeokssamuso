import re
from datetime import date
from email.utils import parsedate_to_datetime

SEGMENT_SEPARATOR = " · "
ORGANIZER_PREFIX = "주최 "
APPLY_PREFIX = "접수 "
DATE_RANGE = re.compile(r"(\d{4})\.(\d{2})\.(\d{2})\s*~\s*(\d{4})\.(\d{2})\.(\d{2})")
TRAILING_NOTE = re.compile(r"\s*[(\[（]([^()\[\]（）]*)[)\]）]\s*$")
DECORATION = re.compile(r"[~～]|상금")
LEADING_TAG = re.compile(r"^\s*[\[【]([^\[\]【】]*)[\]】]\s*")
PRIZE = "상금"
COMPANY_MARK = re.compile(r"주식회사|[(（][^()（）]*[)）]")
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


def normalize_organizer(organizer):
    return _squash(COMPANY_MARK.sub("", organizer or ""))


def normalize_title(title, organizer=""):
    title = title or ""
    while (match := TRAILING_NOTE.search(title)) and DECORATION.search(match.group(1)):
        title = title[: match.start()]
    while (match := LEADING_TAG.match(title)) and _is_decorative_tag(match.group(1), organizer):
        title = title[match.end() :]
    return _squash(title)


def dedup_key(title, organizer, apply_starts_on, apply_ends_on):
    organizer = normalize_organizer(organizer)
    normalized = normalize_title(title, organizer)
    if organizer and apply_ends_on:
        return (normalized, organizer, apply_ends_on)
    return (normalized, apply_starts_on, apply_ends_on)


def _is_decorative_tag(tag, organizer):
    return PRIZE in tag or (bool(organizer) and normalize_organizer(tag) == organizer)


def _squash(text):
    return NOISE.sub("", text.lower())


def _to_date(year, month, day):
    try:
        return date(int(year), int(month), int(day))
    except ValueError:
        return None
