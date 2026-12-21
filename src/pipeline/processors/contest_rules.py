import re

DEV_PATTERN = re.compile(
    r"(?<![a-z])(ai|ax|dx|it|sw|api|app)(?![a-z])"
    r"|개발|해커톤|코딩|프로그래밍|소프트웨어|알고리즘|데이터|보안|클라우드|로봇|블록체인"
    r"|머신러닝|딥러닝|인공지능|빅데이터|디지털|사이버|코드|엔지니어|메이커|스마트|테크|기술|앱|웹|서버|해킹|반도체|IoT",
    re.IGNORECASE,
)
HACKATHON_PATTERN = re.compile(r"해커톤|hackathon", re.IGNORECASE)
COURSE_PATTERN = re.compile(
    r"부트캠프|수강|캠퍼스|취업캠프|양성|국비|교육과정|집중과정|개강|특강|수료|커리큘럼|과정",
    re.IGNORECASE,
)
SUPPORT_PATTERN = re.compile(r"베타리더|서포터즈|기자단|자격증|스터디", re.IGNORECASE)
BUSINESS_PATTERN = re.compile(r"창업|기업분석|사업계획|사업화|마케팅|홍보", re.IGNORECASE)
PARTICIPATION_TITLE_PATTERN = re.compile(
    r"해커톤|hackathon|컨퍼런스|conference|세미나|밋업|meetup|경진|콘테스트|챌린지|challenge|공모전|대회",
    re.IGNORECASE,
)
BUILD_TITLE_PATTERN = re.compile(r"해커톤|hackathon|개발|코딩|프로그래밍", re.IGNORECASE)
KIND_BY_CATEGORY = {
    "공모전": "CONTEST",
    "교육·강연": "EVENT",
    "대외활동": "OTHER",
}


def mentions_development(contest):
    text = f"{contest.get('source_title') or ''} {contest.get('source_description') or ''}"
    return bool(DEV_PATTERN.search(text))


def guess_kind(contest):
    text = f"{contest.get('source_title') or ''} {contest.get('source_description') or ''}"
    if HACKATHON_PATTERN.search(text):
        return "HACKATHON"
    return KIND_BY_CATEGORY.get(contest.get("source_category"), "OTHER")


def is_out_of_scope(contest):
    title = contest.get("source_title") or ""
    text = f"{title} {contest.get('source_description') or ''}"
    if (COURSE_PATTERN.search(text) or SUPPORT_PATTERN.search(text)) and not PARTICIPATION_TITLE_PATTERN.search(title):
        return True
    return bool(BUSINESS_PATTERN.search(title)) and not BUILD_TITLE_PATTERN.search(title)


def classify_by_rules(contest):
    if mentions_development(contest) and not is_out_of_scope(contest):
        return None
    return {"kind": guess_kind(contest), "is_dev_related": False, "technologies": []}
