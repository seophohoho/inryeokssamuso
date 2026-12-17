import urllib.request
from html.parser import HTMLParser
from urllib.parse import urlparse

USER_AGENT = "ssafy-final-project-student-collector (non-commercial; education project)"
ALLOWED_HOST = "www.gongmoaview.com"
ALLOWED_PREFIX = "/contests/"
UNKNOWN_MARKERS = ("확인 필요", "원문 참고", "원문에서 확인", "공개되지")
SEPARATOR = "\x00"
LABELS = {"대상": "audience", "분야": "field", "지역": "region", "혜택·상금": "prize", "활동 기간": "activity", "장소·방식": "mode"}


def is_allowed_url(url):
    parsed = urlparse(url or "")
    return parsed.scheme == "https" and parsed.netloc == ALLOWED_HOST and parsed.path.startswith(ALLOWED_PREFIX)


def fetch_page(url, timeout=20):
    if not is_allowed_url(url):
        raise ValueError("허용되지 않은 주소입니다.")
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read().decode("utf-8", "replace")


class _FactsParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_facts = False
        self.depth = 0
        self.target = None
        self.label = None
        self.muted = False
        self.in_small = False
        self.buffer = []
        self.facts = {}

    def handle_starttag(self, tag, attrs):
        classes = (dict(attrs).get("class") or "").split()
        if tag == "dl" and "facts" in classes:
            self.in_facts = True
            self.depth = 1
            return
        if not self.in_facts:
            return
        if tag == "dl":
            self.depth += 1
        elif tag == "small":
            self.in_small = True
        elif tag == "span" and self.target == "dd":
            self.buffer.append(SEPARATOR)
        elif tag in ("dt", "dd"):
            self.target = tag
            self.buffer = []
            self.muted = "muted" in classes

    def handle_endtag(self, tag):
        if not self.in_facts:
            return
        if tag == "dl":
            self.depth -= 1
            if self.depth == 0:
                self.in_facts = False
        elif tag == "small":
            self.in_small = False
        elif tag == self.target:
            joiner = ", " if self.label == "대상" else " "
            parts = [" ".join(part.split()) for part in "".join(self.buffer).split(SEPARATOR)]
            text = joiner.join(part for part in parts if part)
            if tag == "dt":
                self.label = text
            elif self.label in LABELS and text and not self.muted:
                self.facts.setdefault(LABELS[self.label], text)
            self.target = None

    def handle_data(self, data):
        if not (self.in_facts and self.target):
            return
        if self.in_small and self.label == "대상":
            return
        self.buffer.append(data + " " if self.target == "dd" else data)


def parse_facts(page):
    parser = _FactsParser()
    parser.feed(page)
    facts = {}
    for key, value in parser.facts.items():
        if any(marker in value for marker in UNKNOWN_MARKERS):
            continue
        facts[key] = value
    return facts
