import re

DEV_PATTERN = re.compile(
    r"(?<![a-z])(ai|ax|dx|it|sw|api|app)(?![a-z])"
    r"|개발|해커톤|코딩|프로그래밍|소프트웨어|알고리즘|데이터|보안|클라우드|로봇|블록체인"
    r"|머신러닝|딥러닝|인공지능|빅데이터|디지털|사이버|코드|엔지니어|메이커|스마트|테크|기술|앱|웹|서버|해킹|반도체|IoT",
    re.IGNORECASE,
)
HACKATHON_PATTERN = re.compile(r"해커톤|hackathon", re.IGNORECASE)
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


def classify_by_rules(contest):
    if mentions_development(contest):
        return None
    return {"kind": guess_kind(contest), "is_dev_related": False, "technologies": []}
