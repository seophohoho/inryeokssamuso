import logging
import time

from collectors import contest_detail
from processors import repository

logger = logging.getLogger(__name__)
LIMIT = 10
DELAY_SECONDS = 3


def build_summary(contest, facts):
    parts = []
    audience = facts.get("audience")
    field = facts.get("field")
    head = " ".join(value for value in (f"{audience} 대상" if audience else None, f"{field} 분야" if field else None) if value)
    if head:
        parts.append(f"{head} 공고입니다.")
    if contest.get("organizer"):
        parts.append(f"주최는 {contest['organizer']}입니다.")
    if facts.get("activity"):
        parts.append(f"활동 기간은 {facts['activity']}입니다.")
    if facts.get("mode"):
        parts.append(f"진행 방식은 {facts['mode']}입니다.")
    if facts.get("prize"):
        parts.append(f"혜택은 {facts['prize']}입니다.")
    if facts.get("region"):
        parts.append(f"지역은 {facts['region']}입니다.")
    return " ".join(parts) or None


def enrich(conn, repo=repository, fetch=contest_detail.fetch_page, sleep=time.sleep, limit=LIMIT):
    contests = repo.load_without_detail(conn, limit)
    counts = {"enriched": 0, "empty": 0, "failed": 0}
    for index, contest in enumerate(contests):
        if index:
            sleep(DELAY_SECONDS)
        try:
            facts = contest_detail.parse_facts(fetch(contest["source_url"]))
            summary = build_summary(contest, facts)
            if summary is None:
                counts["empty"] += 1
                continue
            repo.save_detail(conn, contest["id"], facts.get("audience"), summary)
            counts["enriched"] += 1
        except Exception:
            conn.rollback()
            logger.exception("공고 상세 정보를 가져오지 못했습니다: %s", contest["id"])
            counts["failed"] += 1
    return counts
