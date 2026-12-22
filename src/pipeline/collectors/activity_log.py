import json
import logging
import os
from datetime import UTC, datetime, timedelta
from pathlib import Path

from collectors import activity_repository

FILE_NAME_FORMAT = "%Y%m%dT%H%M"
CLOSED_AFTER = timedelta(minutes=2)
REPEAT_WINDOW = timedelta(seconds=30)
RETENTION = timedelta(days=7)
SEARCH_KINDS = ("CONTEST_SEARCH", "POST_SEARCH", "STUDENT_SEARCH")

logger = logging.getLogger(__name__)


def load(conn, folder=None, now=None):
    paths = closed_files(Path(folder or os.environ["ACTIVITY_LOG_DIR"]), now or datetime.now(UTC))
    events, broken_count = read_events(paths)
    saved_count = 0
    if events:
        with conn, conn.cursor() as cur:
            stored = _load_stored_searches(cur, events)
            saved_count = activity_repository.insert_events(cur, without_repeats(events, stored))
    for path in paths:
        path.unlink(missing_ok=True)
    if broken_count:
        logger.warning("읽을 수 없는 활동 로그 %d줄을 건너뛰었습니다.", broken_count)
    return {"files": len(paths), "read": len(events), "saved": saved_count, "broken": broken_count}


def purge(conn, folder=None, now=None):
    moment = (now or datetime.now(UTC)) - RETENTION
    expired = [path for path in Path(folder or os.environ["ACTIVITY_LOG_DIR"]).glob("*.jsonl") if _opened_at(path) < moment]
    for path in expired:
        path.unlink(missing_ok=True)
    if expired:
        logger.warning("옮기지 못한 채 보관 기간이 지난 활동 로그 파일 %d개를 지웠습니다.", len(expired))
    with conn, conn.cursor() as cur:
        return {"files": len(expired), "rows": activity_repository.delete_events_before(cur, moment)}


def closed_files(folder, now):
    return sorted(path for path in folder.glob("*.jsonl") if _opened_at(path) + CLOSED_AFTER <= now)


def read_events(paths):
    events, broken_count = [], 0
    for path in paths:
        for line in path.read_bytes().splitlines():
            try:
                event = json.loads(line)
            except ValueError:
                broken_count += 1
                continue
            events.append({**event, "occurred_at": datetime.fromisoformat(event["occurred_at"])})
    return events, broken_count


def without_repeats(events, stored):
    stored_ids = {event["id"] for event in stored}
    fresh = [event for event in events if event["id"] not in stored_ids]
    kept, last_kept_at = [], {}
    for event in sorted([*stored, *fresh], key=lambda event: (event["occurred_at"], event["id"])):
        is_stored = event["id"] in stored_ids
        if event["kind"] in SEARCH_KINDS:
            key = (event["user_id"], event["kind"], event["keyword"])
            previous = last_kept_at.get(key)
            if not is_stored and previous and event["occurred_at"] - previous <= REPEAT_WINDOW:
                continue
            last_kept_at[key] = event["occurred_at"]
        if not is_stored:
            kept.append(event)
    return kept


def _opened_at(path):
    return datetime.strptime(path.stem, FILE_NAME_FORMAT).replace(tzinfo=UTC)


def _load_stored_searches(cur, events):
    searches = [event for event in events if event["kind"] in SEARCH_KINDS]
    if not searches:
        return []
    times = [event["occurred_at"] for event in searches]
    return activity_repository.load_events(
        cur, SEARCH_KINDS, {event["user_id"] for event in searches}, min(times) - REPEAT_WINDOW, max(times)
    )
