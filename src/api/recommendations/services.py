from dataclasses import dataclass, field

from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied

from common.exceptions import ApiError
from contests import search as contest_search
from profiles import student_search
from profiles.models import Profile, ProfileTechnology
from recommendations import ai, explain, ranking, retrieval
from recommendations.models import RecommendationItem, RecommendationRequest
from recruitment import search as post_search
from recruitment.models import RecruitmentPost, RecruitmentPostTechnology
from technologies.models import Technology

Kind = RecommendationRequest.Kind
MATCH_EXACT = "EXACT"
MATCH_SIMILAR = "SIMILAR"
TARGET_KEY = {Kind.TEAMMATE: "student", Kind.TEAM: "post", Kind.CONTEST: "contest"}
TARGET_FIELD = {Kind.TEAMMATE: "target_user_id", Kind.TEAM: "target_post_id", Kind.CONTEST: "target_contest_id"}
ID_FIELD = {Kind.TEAMMATE: "user_id", Kind.TEAM: "id", Kind.CONTEST: "id"}
INDEX = {Kind.TEAMMATE: "students", Kind.TEAM: "recruitment_posts", Kind.CONTEST: "contests"}
SOURCE_FIELDS = {Kind.TEAMMATE: retrieval.STUDENT_FIELDS, Kind.TEAM: retrieval.POST_FIELDS, Kind.CONTEST: retrieval.CONTEST_FIELDS}
ITEM = {Kind.TEAMMATE: student_search.to_item, Kind.TEAM: post_search.to_item, Kind.CONTEST: contest_search.to_item}
EVIDENCE = {
    Kind.TEAMMATE: ranking.student_evidence_candidates,
    Kind.TEAM: ranking.post_evidence_candidates,
    Kind.CONTEST: ranking.contest_evidence_candidates,
}


@dataclass
class Plan:
    query_text: str
    technology_ids: list = field(default_factory=list)
    roles: list = field(default_factory=list)
    keywords: set = field(default_factory=set)
    focus_words: set = field(default_factory=set)
    stored_conditions: dict = field(default_factory=dict)
    post: RecruitmentPost | None = None


def _names(ids):
    return {str(item.pk): item.name for item in Technology.objects.filter(pk__in=ids)}


def _own_profile(user):
    profile = Profile.objects.filter(user=user).first()
    if profile is None:
        raise ApiError("NOT_FOUND", "내 프로필이 없습니다.", 404)
    technology_ids = [str(item) for item in ProfileTechnology.objects.filter(profile=profile).values_list("technology_id", flat=True)]
    names = _names(technology_ids)
    projects = list(profile.projects.order_by("created_at"))
    lines = []
    if profile.introduction:
        lines.append(profile.introduction)
    for project in projects:
        lines.extend([project.title, project.description])
    if not lines:
        raise ApiError("NOT_FOUND", "추천에 쓸 소개나 프로젝트가 프로필에 없습니다.", 404)
    text = "\n".join(lines)
    if profile.desired_roles:
        text += "\n희망 역할: " + ", ".join(profile.desired_roles)
    if names:
        text += "\n보유 기술: " + ", ".join(names.values())
    return Plan(
        query_text=text,
        technology_ids=technology_ids,
        roles=list(profile.desired_roles),
        keywords=ranking.keywords(text),
    )


def _teammate_plan(user, data):
    conditions = data["conditions"]
    roles = list(conditions["roles"])
    technology_ids = [str(item) for item in conditions["technology_ids"]]
    post = None
    if data["post_id"]:
        post = RecruitmentPost.objects.filter(pk=data["post_id"]).first()
        if post is None:
            raise ApiError("NOT_FOUND", "모집글이 없습니다.", 404)
        if post.author_id != user.pk:
            raise PermissionDenied()
        roles = roles or list(post.roles)
        if not technology_ids:
            technology_ids = [str(item) for item in RecruitmentPostTechnology.objects.filter(post=post).values_list("technology_id", flat=True)]
    names = _names(technology_ids)
    lines = []
    if post:
        lines.extend([post.title, post.description])
    if roles:
        lines.append("찾는 역할: " + ", ".join(roles))
    if names:
        lines.append("필요한 기술: " + ", ".join(names.values()))
    text = "\n".join(lines)
    return Plan(
        query_text=text,
        technology_ids=technology_ids,
        roles=roles,
        keywords=ranking.keywords(text),
        focus_words={word.lower() for word in [*roles, *names.values()]},
        stored_conditions={"roles": conditions["roles"], "technology_ids": [str(item) for item in conditions["technology_ids"]]},
        post=post,
    )


def _team_plan(user, data):
    return _own_profile(user)


def _contest_plan(user, data):
    plan = _own_profile(user)
    plan.roles = []
    return plan


PLANNERS = {Kind.TEAMMATE: _teammate_plan, Kind.TEAM: _team_plan, Kind.CONTEST: _contest_plan}


def _find(kind, vector, user, size):
    if kind == Kind.TEAMMATE:
        return retrieval.find_students(vector, user.pk, size)
    if kind == Kind.TEAM:
        return retrieval.find_posts(vector, user.pk, size)
    return retrieval.find_contests(vector, size)


def _roles_of(kind, source):
    if kind == Kind.TEAMMATE:
        return source.get("desired_roles")
    if kind == Kind.TEAM:
        return source.get("roles")
    return None


def _fact(kind, source, matched_technologies, matched_roles, match_type=None):
    if kind == Kind.TEAMMATE:
        match = "요청한 역할과 기술을 모두 갖춤" if match_type == MATCH_EXACT else "조건과 완전히 같지는 않지만 비슷함"
        technologies = ", ".join(item["name"] for item in source.get("technologies") or [])
        projects = ", ".join(project["title"] for project in source.get("projects") or [])
        return (
            f"조건 일치 여부: {match} / 희망 역할: {', '.join(source.get('desired_roles') or []) or '없음'} / 기술: {technologies or '없음'} / "
            f"프로젝트: {projects or '없음'} / 소개: {(source.get('introduction') or '')[:80]} / "
            f"겹치는 기술: {', '.join(matched_technologies) or '없음'} / 맞는 역할: {', '.join(matched_roles) or '없음'}"
        )
    if kind == Kind.TEAM:
        return (
            f"모집글 제목: {source.get('title')} / 구하는 역할: {', '.join(source.get('roles') or []) or '없음'} / "
            f"겹치는 기술: {', '.join(matched_technologies) or '없음'} / 맞는 역할: {', '.join(matched_roles) or '없음'}"
        )
    return (
        f"공고 제목: {source.get('source_title')} / 요약: {(source.get('summary') or '')[:80]} / "
        f"겹치는 기술: {', '.join(matched_technologies) or '없음'}"
    )


def _rank(kind, plan, hits, size, names, match_type=None):
    entries = []
    strength_words = plan.focus_words or plan.keywords
    for hit in hits:
        source = hit["source"]
        technology_ratio = ranking.overlap(plan.technology_ids, source.get("technology_ids"))
        role_ratio = ranking.overlap(plan.roles, _roles_of(kind, source)) if plan.roles else None
        matched_technologies = ranking.matched_names(plan.technology_ids, source.get("technology_ids"), names)
        matched_roles = [role for role in plan.roles if role in (_roles_of(kind, source) or [])]
        raw = ranking.raw_score(hit["similarity"], technology_ratio, role_ratio)
        entries.append(
            {
                "source": source,
                "raw": raw,
                "strength": ranking.evidence_strength(EVIDENCE[kind](source), strength_words),
                "match_type": match_type,
                "score": round(raw, 2),
                "evidence": ranking.pick_evidence(EVIDENCE[kind](source), plan.keywords),
                "matched_technologies": matched_technologies,
                "matched_roles": matched_roles,
            }
        )
    entries.sort(key=lambda entry: (-entry["raw"], -entry["strength"], str(entry["source"][ID_FIELD[kind]])))
    return entries[:size]


def _render(kind, rank, score, reason, evidence, source, match_type=None):
    item = {
        "rank": rank,
        "score": score,
        "reason": reason,
        "evidence": evidence,
        TARGET_KEY[kind]: ITEM[kind](source),
    }
    if kind == Kind.TEAMMATE:
        item = {"rank": rank, "match_type": match_type, **{key: value for key, value in item.items() if key != "rank"}}
    return item


def _payload(request, items):
    return {
        "id": str(request.pk),
        "kind": request.kind,
        "items": items,
        "created_at": timezone.localtime(request.created_at).isoformat(),
    }


def _stored_conditions(plan, data):
    stored = dict(plan.stored_conditions)
    if data["post_id"]:
        stored["post_id"] = str(data["post_id"])
    return stored


def _collect(kind, plan, vector, user, data, names):
    size = data["size"]
    if kind != Kind.TEAMMATE:
        return _rank(kind, plan, _find(kind, vector, user, size), size, names)
    has_criteria = bool(plan.roles or plan.technology_ids)
    entries = []
    if has_criteria:
        hits = retrieval.find_students(vector, user.pk, size, plan.roles, plan.technology_ids)
        entries = _rank(kind, plan, hits, size, names, MATCH_EXACT)
        if len(entries) < size:
            remaining = size - len(entries)
            hits = retrieval.find_students_without_vector(user.pk, remaining, plan.roles, plan.technology_ids)
            unwritten = _rank(kind, plan, hits, remaining, names, MATCH_EXACT)
            entries += [{**entry, "without_text": True} for entry in unwritten]
    if len(entries) < size and (data["include_similar"] or not has_criteria):
        remaining = size - len(entries)
        taken = [entry["source"]["user_id"] for entry in entries]
        hits = retrieval.find_students(vector, user.pk, remaining, exclude_ids=taken)
        entries += _rank(kind, plan, hits, remaining, names, MATCH_SIMILAR)
    return entries


def create_recommendation(user, data):
    kind = data["kind"]
    plan = PLANNERS[kind](user, data)
    request_fields = {
        "requester": user,
        "kind": kind,
        "post": plan.post,
        "conditions": _stored_conditions(plan, data),
        "model_name": ai.chat_model(),
    }
    try:
        vector = ai.embed(plan.query_text)
        entries = _collect(kind, plan, vector, user, data, _names(plan.technology_ids))
        facts = [
            _fact(kind, entry["source"], entry["matched_technologies"], entry["matched_roles"], entry["match_type"])
            for entry in entries
        ]
        fallbacks = [
            ranking.template_reason(
                kind, entry["matched_technologies"], entry["matched_roles"], entry["match_type"] == MATCH_SIMILAR
            )
            for entry in entries
        ]
        reasons = explain.write_reasons(plan.query_text, facts, fallbacks)
        reasons = [
            ranking.condition_reason(entry["matched_technologies"], entry["matched_roles"]) if entry.get("without_text") else reason
            for entry, reason in zip(entries, reasons, strict=True)
        ]
    except ApiError:
        RecommendationRequest.objects.create(status=RecommendationRequest.Status.FAILED, **request_fields)
        raise
    with transaction.atomic():
        request = RecommendationRequest.objects.create(status=RecommendationRequest.Status.SUCCEEDED, **request_fields)
        rows = [
            RecommendationItem(
                request=request,
                rank=rank,
                score=entry["score"],
                reason=reason,
                evidence=entry["evidence"],
                match_type=entry["match_type"],
                **{TARGET_FIELD[kind]: entry["source"][ID_FIELD[kind]]},
            )
            for rank, (entry, reason) in enumerate(zip(entries, reasons, strict=True), start=1)
        ]
        RecommendationItem.objects.bulk_create(rows)
    items = [
        _render(kind, row.rank, row.score, row.reason, row.evidence, entry["source"], row.match_type)
        for row, entry in zip(rows, entries, strict=True)
    ]
    return _payload(request, items)


def get_recommendation(user, recommendation_id):
    request = RecommendationRequest.objects.filter(
        pk=recommendation_id, requester=user, status=RecommendationRequest.Status.SUCCEEDED
    ).first()
    if request is None:
        raise ApiError("NOT_FOUND", "추천 결과가 없습니다.", 404)
    kind = request.kind
    rows = list(request.items.order_by("rank"))
    target_ids = [getattr(row, TARGET_FIELD[kind]) for row in rows]
    sources = retrieval.load_sources(INDEX[kind], ID_FIELD[kind], target_ids, SOURCE_FIELDS[kind])
    items = []
    for row, target_id in zip(rows, target_ids, strict=True):
        source = sources.get(str(target_id))
        if source is not None:
            items.append(_render(kind, row.rank, row.score, row.reason, row.evidence, source, row.match_type))
    return _payload(request, items)
