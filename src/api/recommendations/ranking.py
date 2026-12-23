import re

WEIGHT_SIMILARITY = 0.6
WEIGHT_TECHNOLOGY = 0.25
WEIGHT_ROLE = 0.15
EVIDENCE_LIMIT = 3
EXCERPT_CHARS = 120
TOKEN = re.compile(r"[0-9A-Za-z가-힣+#./]+")
SOURCE_ORDER = {"PROFILE_PROJECT": 0, "GITHUB_REPOSITORY": 1, "PROFILE": 2, "RECRUITMENT_POST": 3, "CONTEST": 4}


def overlap(wanted, owned):
    wanted = {str(item) for item in wanted or []}
    if not wanted:
        return None
    return len(wanted & {str(item) for item in owned or []}) / len(wanted)


def score(similarity, technology_ratio, role_ratio):
    return round(raw_score(similarity, technology_ratio, role_ratio), 2)


def raw_score(similarity, technology_ratio, role_ratio):
    parts = [(WEIGHT_SIMILARITY, min(max(similarity, 0.0), 1.0))]
    if technology_ratio is not None:
        parts.append((WEIGHT_TECHNOLOGY, technology_ratio))
    if role_ratio is not None:
        parts.append((WEIGHT_ROLE, role_ratio))
    total = sum(weight for weight, _ in parts)
    return sum(weight * value for weight, value in parts) / total


def keywords(*texts):
    words = set()
    for text in texts:
        for token in TOKEN.findall((text or "").lower()):
            if len(token) >= 2:
                words.add(token)
    return words


def _excerpt(*parts):
    return ": ".join(part.strip() for part in parts if part and part.strip())[:EXCERPT_CHARS]


def student_evidence_candidates(source):
    candidates = []
    for project in source.get("projects") or []:
        candidates.append(("PROFILE_PROJECT", project["id"], _excerpt(project.get("title"), project.get("description"))))
    for repository in source.get("github_repositories") or []:
        candidates.append(("GITHUB_REPOSITORY", repository["id"], _excerpt(repository.get("name"), repository.get("description"))))
    if source.get("introduction"):
        candidates.append(("PROFILE", source["user_id"], _excerpt(source["introduction"])))
    return candidates


def post_evidence_candidates(source):
    candidates = [("RECRUITMENT_POST", source["id"], _excerpt(source.get("title"), source.get("description")))]
    if source.get("contest_id"):
        candidates.append(("CONTEST", source["contest_id"], _excerpt(source.get("contest_title"))))
    return candidates


def contest_evidence_candidates(source):
    return [("CONTEST", source["id"], _excerpt(source.get("source_title"), source.get("summary")))]


def pick_evidence(candidates, wanted_words):
    scored = []
    for order, (source_type, source_id, excerpt) in enumerate(candidates):
        if not excerpt:
            continue
        lowered = excerpt.lower()
        hits = sum(1 for word in wanted_words if word in lowered)
        scored.append((-hits, SOURCE_ORDER[source_type], order, source_type, source_id, excerpt))
    scored.sort()
    matched = [item for item in scored if item[0] < 0]
    chosen = (matched or scored)[: EVIDENCE_LIMIT if matched else 1]
    return [{"source_type": item[3], "source_id": item[4], "excerpt": item[5]} for item in chosen]


def evidence_strength(candidates, wanted_words):
    count = 0
    for _, _, excerpt in candidates:
        lowered = (excerpt or "").lower()
        if any(word in lowered for word in wanted_words):
            count += 1
    return count


def matched_names(wanted_ids, owned, names):
    owned_ids = {str(item) for item in owned or []}
    return [names[item] for item in (str(i) for i in wanted_ids or []) if item in owned_ids and item in names]


def template_reason(kind, matched_technologies, matched_roles, similar=False):
    subject = {"TEAMMATE": "이 교육생은", "TEAM": "이 모집글은", "CONTEST": "이 공고는"}[kind]
    if similar:
        facts = []
        if matched_technologies:
            facts.append(f"{', '.join(matched_technologies)} 기술이 겹치고")
        if matched_roles:
            facts.append(f"{', '.join(matched_roles)} 역할이 맞고")
        return f"{subject} 조건과 완전히 같지는 않지만 {' '.join(facts)} 글의 의미가 가깝습니다.".replace("  ", " ")
    facts = []
    if matched_technologies:
        facts.append(f"{', '.join(matched_technologies)} 기술이 겹치고")
    if matched_roles:
        facts.append(f"{', '.join(matched_roles)} 역할이 맞고")
    if not facts:
        return f"{subject} 요청한 내용과 글의 의미가 가깝습니다."
    return f"{subject} {' '.join(facts)} 글의 의미도 가깝습니다."


def condition_reason(matched_technologies, matched_roles):
    facts = []
    if matched_roles:
        facts.append(f"희망 역할: {', '.join(matched_roles)}")
    if matched_technologies:
        facts.append(f"보유 기술: {', '.join(matched_technologies)}")
    return f"요청한 조건에 맞습니다. {' / '.join(facts)}"
