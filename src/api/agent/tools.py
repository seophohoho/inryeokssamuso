import json
import re

from rest_framework.exceptions import ValidationError

from common.exceptions import ApiError
from contests import search as contest_search
from contests.models import Contest
from profiles import affiliations, choices, student_search
from recommendations import services as recommendation_services
from recommendations.serializers import MAX_SIZE as RECOMMENDATION_LIMIT, RecommendationInputSerializer
from technologies.models import Technology, TechnologyAlias

MAX_RESULTS = 8
DEFAULT_SIZE = 3
EVIDENCE_LABELS = {"PROFILE_PROJECT": "프로젝트", "GITHUB_REPOSITORY": "GitHub 저장소", "PROFILE": "소개"}
ELIGIBILITY_FIELDS = ("누구나", "일반인", "대학생", "대학원생", "고등학생", "중학생", "청소년", "기타")


def _definition(name, description, properties, required=()):
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {"type": "object", "properties": properties, "required": list(required)},
        },
    }


def _roles(description):
    return {"type": "array", "items": {"type": "string", "enum": choices.roles()}, "description": description}


def _technology_names(description):
    return {"type": "array", "items": {"type": "string"}, "description": description}


def _page():
    return {"type": "integer", "minimum": 1, "description": "결과 페이지. 다음 사람들을 보려면 1씩 올린다. 기본 1"}


def _size():
    return {
        "type": "integer",
        "minimum": 1,
        "maximum": MAX_RESULTS,
        "description": f"가져올 개수. 사용자가 말한 인원을 그대로 넣는다. 말하지 않았으면 3. 최대 {MAX_RESULTS}",
    }


def definitions():
    return [
        _definition(
            "recommend_teammates",
            "조건에 맞는 팀원 후보를 추천한다. 기본은 조건에 정확히 맞는 사람만 찾는다. 역할이 여러 개이고 역할마다 인원이 다르면 역할마다 따로 호출한다.",
            {
                "roles": _roles("찾는 역할. 하나라도 희망하면 일치로 본다."),
                "technology_names": _technology_names(
                    "반드시 갖춰야 하는 기술 이름 목록. 사용자가 말한 언어, 프레임워크, 도구는 모두 여기에 넣는다. 예: 자바 -> Java"
                ),
                "include_similar": {
                    "type": "boolean",
                    "description": "정확히 맞는 사람이 모자랄 때 비슷한 사람으로 채울지. 사용자가 원할 때만 true",
                },
                "exclude_nicknames": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "결과에서 뺄 닉네임 목록. 이미 소개한 사람 말고 다른 사람을 원할 때 앞서 소개한 닉네임을 모두 넣는다",
                },
                "size": _size(),
            },
        ),
        _definition(
            "search_contests",
            "공모전과 해커톤을 검색한다.",
            {
                "keyword": {"type": "string", "description": "검색어"},
                "kind": {"type": "string", "enum": [kind for kind, _ in Contest.Kind.choices]},
                "open_only": {"type": "boolean", "description": "접수 마감 전이거나 마감일이 없는 것만. 기본값 true. 마감된 것도 보여 달라고 할 때만 false"},
                "sort": {"type": "string", "enum": ["latest", "deadline"], "description": "deadline은 마감 임박 순"},
                "size": _size(),
            },
        ),
        _definition(
            "recommend_contests",
            "사용자 본인의 프로필(소개, 프로젝트, 보유 기술)에 맞는 공모전을 추천한다. 나한테 맞는 공모전을 물을 때 쓴다. 검색어나 종류로 찾을 때는 search_contests를 쓴다.",
            {"size": _size()},
        ),
        _definition(
            "search_students",
            "교육생을 조건으로 조회한다. 순위를 매기지 않고 조건에 맞는 사람을 보여 준다. 사용자가 말한 조건만 넣는다.",
            {
                "keyword": {
                    "type": "string",
                    "description": "소개와 프로젝트에서 찾을 일반 단어. 기술 이름은 넣지 말고 technology_names에 넣는다",
                },
                "technology_names": _technology_names(
                    "갖춰야 하는 기술 이름 목록. 사용자가 말한 언어, 프레임워크, 도구는 모두 여기에 넣는다. 예: 자바 -> Java"
                ),
                "desired_role": {"type": "string", "enum": choices.roles()},
                "participation_status": {"type": "string", "enum": ["SEEKING", "IN_TEAM", "NOT_SEEKING"]},
                "campus": {"type": "string", "enum": affiliations.campus_codes()},
                "cohort": {"type": "integer", "enum": affiliations.cohorts()},
                "class_no": {"type": "integer", "enum": affiliations.classes()},
                "size": _size(),
                "page": _page(),
            },
        ),
    ]


IGNORED_CHARACTERS = str.maketrans("", "", " \t.-_'")


def normalize_technology_name(value):
    return str(value).casefold().translate(IGNORED_CHARACTERS)


def _technology_lookup():
    lookup = {}
    for technology in Technology.objects.order_by("name"):
        lookup.setdefault(normalize_technology_name(technology.name), technology)
    for alias in TechnologyAlias.objects.select_related("technology").order_by("alias"):
        lookup.setdefault(normalize_technology_name(alias.alias), alias.technology)
    return lookup


def resolve_technologies(names):
    lookup = _technology_lookup()
    found, unknown = [], []
    for name in names or []:
        cleaned = str(name).strip()
        key = normalize_technology_name(cleaned)
        if not key:
            continue
        technology = lookup.get(key)
        if technology is None:
            unknown.append(cleaned)
        elif technology not in found:
            found.append(technology)
    return found, unknown


def _size_of(arguments):
    value = arguments.get("size")
    if isinstance(value, int) and 1 <= value <= MAX_RESULTS:
        return value
    return DEFAULT_SIZE


def _student_line(item, score=None):
    line = {
        "nickname": item["nickname"],
        "participation_status": item["participation_status"],
        "campus": item.get("campus"),
        "cohort": item.get("cohort"),
        "class_no": item.get("class_no"),
        "desired_roles": item["desired_roles"],
        "technologies": [technology["name"] for technology in item["technologies"]],
    }
    if score is not None:
        line["score"] = score
    return line


def _page_of(arguments):
    value = arguments.get("page")
    return value if isinstance(value, int) and value >= 1 else 1


def _contest_line(item):
    return {
        "id": str(item["id"]),
        "title": item["source_title"],
        "kind": item["kind"],
        "organizer": item.get("organizer"),
        "apply_ends_on": item.get("apply_ends_on"),
        "summary": item.get("summary"),
    }


def recommend_teammates(user, arguments):
    technologies, unknown = resolve_technologies(arguments.get("technology_names"))
    roles = [role for role in arguments.get("roles") or [] if role in choices.roles()]
    if not roles and not technologies:
        return {"error": "역할이나 기술 중 하나는 필요합니다.", "unknown_technologies": unknown}, None
    size = _size_of(arguments)
    excluded = {str(name).strip().casefold() for name in arguments.get("exclude_nicknames") or [] if str(name).strip()}
    include_similar = bool(arguments.get("include_similar"))
    serializer = RecommendationInputSerializer(
        data={
            "kind": "TEAMMATE",
            "conditions": {"roles": roles, "technology_ids": [str(technology.pk) for technology in technologies]},
            "include_similar": include_similar,
            "size": min(size + len(excluded), RECOMMENDATION_LIMIT),
        }
    )
    serializer.is_valid(raise_exception=True)
    data = recommendation_services.create_recommendation(user, serializer.validated_data)
    items = [item for item in data["items"] if item["student"]["nickname"].casefold() not in excluded][:size]
    exact = [item for item in items if item["match_type"] == "EXACT"]
    result = {
        "requested_size": size,
        "max_size": MAX_RESULTS,
        "exact_count": len(exact),
        "similar_included": include_similar,
        "unknown_technologies": unknown,
        "candidates": [
            {
                "rank": item["rank"],
                "match_type": item["match_type"],
                "reason": item["reason"],
                "evidence": [
                    {"from": EVIDENCE_LABELS.get(entry["source_type"], "프로필"), "text": entry["excerpt"]}
                    for entry in item.get("evidence") or []
                ],
                **_student_line(item["student"], item.get("score")),
            }
            for item in items
        ],
    }
    return result, {"recommendation_id": data["id"], "items": items}


def recommend_contests(user, arguments):
    size = _size_of(arguments)
    serializer = RecommendationInputSerializer(data={"kind": "CONTEST", "size": size})
    serializer.is_valid(raise_exception=True)
    data = recommendation_services.create_recommendation(user, serializer.validated_data)
    items = data["items"]
    result = {
        "requested_size": size,
        "max_size": MAX_RESULTS,
        "contests": [
            {"rank": item["rank"], "score": item.get("score"), "reason": item["reason"], **_contest_line(item["contest"])}
            for item in items
        ],
    }
    return result, {"recommendation_id": data["id"], "items": items}


def search_contests(user, arguments):
    params = {"size": _size_of(arguments), "sort": arguments.get("sort") or "latest"}
    for name in ("keyword", "kind"):
        if arguments.get(name):
            params[name] = arguments[name]
    params["open_only"] = arguments.get("open_only") is not False
    items, total = contest_search.search_contests(**params)
    return {"total": total, "contests": [_contest_line(item) for item in items]}, {"contests": items}


def search_students(user, arguments):
    technologies, unknown = resolve_technologies(arguments.get("technology_names"))
    size = _size_of(arguments)
    page = _page_of(arguments)
    params = {"viewer_id": user.pk, "size": size, "page": page}
    for name in ("keyword", "desired_role", "participation_status", "campus", "cohort", "class_no"):
        if arguments.get(name) not in (None, ""):
            params[name] = arguments[name]
    if technologies:
        params["technology_ids"] = [technology.pk for technology in technologies]
    items, total = student_search.search_students(**params)
    result = {
        "total": total,
        "page": page,
        "has_more": page * size < total,
        "unknown_technologies": unknown,
        "students": [_student_line(item) for item in items],
    }
    nickname = str(arguments.get("keyword") or "").strip().casefold()
    cards = [item for item in items if nickname and item["nickname"].casefold() == nickname]
    return result, {"students": items, "cards": cards}


def roster(shown):
    if not shown:
        return []
    return shown.get("students") or [item["student"] for item in shown.get("items") or [] if item.get("student")]


HANDLERS = {
    "recommend_teammates": recommend_teammates,
    "search_contests": search_contests,
    "recommend_contests": recommend_contests,
    "search_students": search_students,
}


PERSON_WORDS = ("사람", "교육생", "팀원", "개발자", "멤버", "동료")
FOLLOW_UP_WORDS = ("거기", "그중", "그 중", "그럼", "같은", "조건", "방금", "아까", "다음", "이어서", "말고", "그 사람", "그사람", "그분", "그 분")
FOLLOW_UP_PATTERN = re.compile(
    rf"(?:{'|'.join(PERSON_WORDS)})들?만|다른\s*(?:{'|'.join(PERSON_WORDS)}|분)|(?<![가-힣])더\s*(?:보여|찾|알려|없|추천|소개|구해|줘)|명\s*(?:만\s*)?더(?![가-힣])"
)
STATUS_WORDS = ("찾는 중", "구하는 중", "구직", "참여", "안 찾", "찾지 않")
TEAM_STATUS_PATTERN = re.compile(r"팀(?:에서|에|을|를|이|은|는|도)?\s*(?:아직\s*)?(?:(?:안|못)\s*)?(?:찾|구[하해한함직]|없|있|속|들)")


def _mentioned(name, value, question):
    if name == "campus":
        return "캠퍼스" in question or any(label in question for label in affiliations.campus_labels(value))
    if name == "cohort":
        return re.search(rf"(?<!\d){re.escape(str(value))}\s*기", question) is not None
    if name == "class_no":
        return "우리 반" in question or re.search(rf"(?<!\d){re.escape(str(value))}\s*반", question) is not None
    return any(word in question for word in STATUS_WORDS) or TEAM_STATUS_PATTERN.search(question) is not None


def _follows_up(question):
    return any(word in question for word in FOLLOW_UP_WORDS) or FOLLOW_UP_PATTERN.search(question) is not None


def drop_carried_conditions(arguments, question):
    new_request = any(word in question for word in PERSON_WORDS)
    if not new_request or _follows_up(question):
        return arguments
    conditions = ("campus", "cohort", "class_no", "participation_status")
    return {
        name: value
        for name, value in arguments.items()
        if name not in conditions or value in (None, "") or _mentioned(name, value, question)
    }


def run(user, name, raw_arguments, question=None):
    handler = HANDLERS.get(name)
    if handler is None:
        return {"error": "알 수 없는 도구입니다."}, None
    try:
        arguments = json.loads(raw_arguments or "{}")
    except ValueError:
        return {"error": "도구 인자를 읽을 수 없습니다."}, None
    if not isinstance(arguments, dict):
        return {"error": "도구 인자를 읽을 수 없습니다."}, None
    ignored = []
    if name == "search_students" and question:
        kept = drop_carried_conditions(arguments, question)
        ignored = [key for key in arguments if key not in kept]
        arguments = kept
    try:
        result, shown = handler(user, arguments)
        if ignored:
            result["ignored_conditions"] = ignored
        return result, shown
    except ApiError as error:
        return {"error": error.message}, None
    except ValidationError:
        return {"error": "조건이 올바르지 않습니다."}, None
