import urllib.request
import xml.etree.ElementTree as ET
from urllib.parse import urlparse

PROVIDER = "gongmoaview"
RSS_URL = "https://www.gongmoaview.com/rss.xml"
CONTEST_PATH_PREFIX = "/contests/"
USER_AGENT = "ssafy-team-matching-collector"
FIELDS = {
    "guid": "guid",
    "title": "title",
    "link": "link",
    "category": "category",
    "description": "description",
    "pub_date": "pubDate",
}


def fetch_feed(url=RSS_URL, timeout=30):
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read()


def parse_feed(content):
    root = ET.fromstring(content)
    entries = []
    for item in root.iter("item"):
        entry = {}
        for key, tag in FIELDS.items():
            text = item.findtext(tag)
            entry[key] = text.strip() if text and text.strip() else None
        entries.append(entry)
    return entries


def is_contest_entry(entry):
    link = entry.get("link")
    if not link:
        return None
    return urlparse(link).path.startswith(CONTEST_PATH_PREFIX)


def is_valid_contest_entry(entry):
    return bool(entry.get("guid") and entry.get("title") and entry.get("link"))
