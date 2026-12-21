import re

ELIGIBILITY_LABELS = ("누구나", "일반인", "대학생", "대학원생", "고등학생", "중학생", "청소년")
ELIGIBILITY_OTHER = "기타"
ELIGIBILITY_ALIASES = {"전체": "누구나", "제한 없음": "누구나", "제한없음": "누구나", "대학교": "대학생"}
FIELD_OTHER = "기타"
FIELD_RULES = (
    ("웹", re.compile(r"웹|(?<![a-z])web(?![a-z])|프론트|백엔드|홈페이지", re.I)),
    ("모바일", re.compile(r"모바일|앱(?!솔)|(?<![a-z])app(?![a-z])|android|ios", re.I)),
    ("AI/데이터", re.compile(r"(?<![a-z])ai(?![a-z])|인공지능|데이터|머신러닝|딥러닝|llm|에이전트|agent", re.I)),
    ("게임", re.compile(r"게임|(?<![a-z])game(?![a-z])", re.I)),
)
NATIONWIDE = "전국"
REGION_ALIASES = (
    ("서울", "서울"),
    ("부산", "부산"),
    ("대구", "대구"),
    ("인천", "인천"),
    ("광주", "광주"),
    ("대전", "대전"),
    ("울산", "울산"),
    ("세종", "세종"),
    ("경기", "경기"),
    ("강원", "강원"),
    ("충청북도", "충북"),
    ("충북", "충북"),
    ("충청남도", "충남"),
    ("충남", "충남"),
    ("전라북도", "전북"),
    ("전북", "전북"),
    ("전라남도", "전남"),
    ("전남", "전남"),
    ("경상북도", "경북"),
    ("경북", "경북"),
    ("경상남도", "경남"),
    ("경남", "경남"),
    ("제주", "제주"),
)
SPLITTER = re.compile(r"[,·/]")


def normalize_eligibility(raw):
    if not raw:
        return []
    labels = []
    for token in SPLITTER.split(raw):
        token = " ".join(token.split())
        if not token:
            continue
        token = ELIGIBILITY_ALIASES.get(token, token)
        label = token if token in ELIGIBILITY_LABELS else ELIGIBILITY_OTHER
        if label not in labels:
            labels.append(label)
    return labels


def classify_field(raw, title):
    text = f"{raw or ''} {title or ''}"
    labels = [label for label, pattern in FIELD_RULES if pattern.search(text)]
    return labels or [FIELD_OTHER]


def normalize_region(raw):
    if not raw:
        return None
    if NATIONWIDE in raw:
        return NATIONWIDE
    for alias, region in REGION_ALIASES:
        if alias in raw:
            return region
    return None
