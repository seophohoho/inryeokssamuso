import json
import os
import urllib.request

BASE_URL = "https://api.anthropic.com/v1"
ANTHROPIC_VERSION = "2023-06-01"
DEFAULT_MODEL = "claude-haiku-5-5"
MAX_TOKENS = 8000
KINDS = ("CONTEST", "HACKATHON", "EVENT", "OTHER")

SYSTEM_PROMPT = (
    "너는 개발자 팀 매칭 서비스의 공모전·행사 분류기다. 입력은 번호가 붙은 공고 목록이다.\n"
    "각 공고마다 아래 값을 정한다.\n"
    "- kind: CONTEST(공모전·경진대회), HACKATHON(해커톤), EVENT(행사·강연·교육), OTHER(그 밖의 활동) 중 하나\n"
    "- is_dev_related: 개발자가 직접 참가해 결과물을 만들거나 겨루는 활동이면 true. "
    "해커톤, 개발·AI·데이터·보안 분야의 경진대회와 공모전, 개발자 컨퍼런스·세미나·밋업이 해당한다. "
    "게임·앱·웹·소프트웨어를 직접 개발해 출품하는 공모전(예: 게임개발 공모전)도 해당한다. "
    "교육과정·부트캠프·수강생 모집, 취업캠프, 국비지원 교육, 특강, 자격증·스터디·베타리더 모집, 서포터즈, "
    "창업아이디어·기업분석·사업계획 중심 경진대회, AI 도구로 영상·이미지·글을 만드는 콘텐츠 공모, 마케팅, 예술·문학은 false. "
    "AI나 개발이라는 단어가 들어 있어도 위 활동이면 false\n"
    "- technologies: 공고에 분명히 나온 기술 이름만 담은 목록. 허용 목록에 있는 이름만 쓰고 없으면 빈 목록\n"
    '반드시 {"items": [{"id": 번호, "kind": "...", "is_dev_related": true, "technologies": []}]} 형식의 JSON만 답한다.'
)


class LlmNotConfigured(Exception):
    pass


def configured():
    return bool(os.environ.get("ANTHROPIC_API_KEY"))


def build_messages(contests, technology_names):
    lines = []
    for number, contest in enumerate(contests, start=1):
        lines.append(
            f"{number}. 제목: {contest['source_title']} | 분류: {contest.get('source_category') or '없음'} "
            f"| 설명: {contest.get('source_description') or '없음'}"
        )
    allowed = ", ".join(technology_names) if technology_names else "(없음)"
    user = f"허용 기술 목록: {allowed}\n\n공고 목록:\n" + "\n".join(lines)
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user},
    ]


def call_chat(messages, timeout=90):
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise LlmNotConfigured("ANTHROPIC_API_KEY가 없습니다.")
    system, user = messages
    body = json.dumps(
        {
            "model": os.environ.get("ANTHROPIC_MODEL") or DEFAULT_MODEL,
            "max_tokens": MAX_TOKENS,
            "thinking": {"type": "disabled"},
            "system": system["content"],
            "messages": [user],
        }
    ).encode()
    request = urllib.request.Request(
        f"{BASE_URL}/messages",
        data=body,
        headers={"x-api-key": api_key, "anthropic-version": ANTHROPIC_VERSION, "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        blocks = json.loads(response.read())["content"]
    return "".join(block.get("text", "") for block in blocks if block["type"] == "text")


def parse_response(content, count, technology_names):
    allowed = {name.lower(): name for name in technology_names}
    results = {}
    body = content[content.find("{") : content.rfind("}") + 1]
    for item in json.loads(body).get("items", []):
        number = item.get("id")
        if not isinstance(number, int) or not 1 <= number <= count:
            continue
        kind = item.get("kind")
        is_dev = item.get("is_dev_related")
        if kind not in KINDS or not isinstance(is_dev, bool):
            continue
        raw = item.get("technologies")
        names = []
        for name in raw if isinstance(raw, list) else []:
            matched = allowed.get(str(name).strip().lower())
            if matched and matched not in names:
                names.append(matched)
        results[number - 1] = {"kind": kind, "is_dev_related": is_dev, "technologies": names}
    return results


def classify_batch(contests, technology_names, chat=call_chat):
    content = chat(build_messages(contests, technology_names))
    return parse_response(content, len(contests), technology_names)
