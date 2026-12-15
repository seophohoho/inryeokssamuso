import logging

from collectors import gongmoaview, repository

logger = logging.getLogger(__name__)


class CollectionFailed(Exception):
    pass


def collect(conn, fetch=gongmoaview.fetch_feed):
    run_id = repository.start_run(conn, repository.CONTEST_RSS)
    fetched = saved = failed = 0
    try:
        entries = gongmoaview.parse_feed(fetch())
        fetched = len(entries)
        contest_count = 0
        for entry in entries:
            is_contest = gongmoaview.is_contest_entry(entry)
            if is_contest is False:
                continue
            contest_count += 1
            if is_contest is None or not gongmoaview.is_valid_contest_entry(entry):
                failed += 1
                continue
            try:
                repository.save_contest_raw_item(
                    conn, run_id, gongmoaview.PROVIDER, entry["guid"], entry
                )
                saved += 1
            except Exception:
                conn.rollback()
                logger.exception("공고 저장에 실패했습니다: %s", entry.get("guid"))
                failed += 1
        if contest_count == 0:
            raise CollectionFailed("피드에서 공고를 찾지 못했습니다.")
        if saved == 0:
            raise CollectionFailed("공고를 하나도 저장하지 못했습니다.")
    except Exception as error:
        conn.rollback()
        repository.finish_run(
            conn, run_id, repository.FAILED, fetched, saved, failed, _message(error)
        )
        raise
    message = f"공고 {failed}건을 저장하지 못했습니다." if failed else None
    repository.finish_run(
        conn, run_id, repository.SUCCEEDED, fetched, saved, failed, message
    )
    return {"run_id": str(run_id), "fetched": fetched, "saved": saved, "failed": failed}


def _message(error):
    if isinstance(error, CollectionFailed):
        return str(error)
    return f"수집에 실패했습니다. ({type(error).__name__})"
