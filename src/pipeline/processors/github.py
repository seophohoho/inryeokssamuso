import logging
from datetime import date, datetime

logger = logging.getLogger(__name__)


def build_repositories(payloads):
    rows = {}
    failed = 0
    for payload in payloads:
        try:
            row = _build_repository(payload)
        except (TypeError, ValueError):
            logger.warning("저장소의 값이 이상해 건너뜁니다: %s", payload.get("id"))
            failed += 1
            continue
        rows[row["github_repo_id"]] = row
    return list(rows.values()), failed


def build_contributions(calendar):
    return {
        date.fromisoformat(day["date"]): int(day["contributionCount"])
        for week in calendar["weeks"]
        for day in week["contributionDays"]
    }


IGNORED_CHARACTERS = str.maketrans("", "", " \t.-_'")


def normalize_technology_name(value):
    return str(value).casefold().translate(IGNORED_CHARACTERS)


def build_technology_lookup(technologies, aliases):
    lookup = {}
    for name, technology_id in technologies.items():
        lookup.setdefault(normalize_technology_name(name), technology_id)
    for alias, name in aliases.items():
        lookup.setdefault(normalize_technology_name(alias), technologies[name])
    return lookup


def match_technologies(repository, lookup):
    names = [repository["primary_language"], *repository["topics"]]
    keys = (normalize_technology_name(name) for name in names if name)
    return sorted({lookup[key] for key in keys if key in lookup}, key=str)


def pick_profile_technologies(repositories):
    return sorted(
        {
            technology_id
            for repository in repositories
            if not repository["is_fork"] and not repository["is_archived"]
            for technology_id in repository["technology_ids"]
        },
        key=str,
    )


def _build_repository(payload):
    if not isinstance(payload.get("id"), int) or not payload.get("name") or not payload.get("html_url"):
        raise ValueError("필수 값이 없습니다.")
    if not isinstance(payload.get("fork"), bool) or not isinstance(payload.get("archived"), bool):
        raise ValueError("포크·보관 여부가 없습니다.")
    pushed_at = payload.get("pushed_at")
    return {
        "github_repo_id": payload["id"],
        "name": payload["name"],
        "description": payload.get("description"),
        "primary_language": payload.get("language"),
        "topics": list(payload.get("topics") or []),
        "html_url": payload["html_url"],
        "pushed_at": datetime.fromisoformat(pushed_at) if pushed_at else None,
        "is_fork": payload["fork"],
        "is_archived": payload["archived"],
    }
