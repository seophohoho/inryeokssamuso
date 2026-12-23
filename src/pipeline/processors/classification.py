import logging

from processors import contest_rules, llm, repository

logger = logging.getLogger(__name__)
BATCH_SIZE = 20


def classify(conn, repo=repository, classify_batch=llm.classify_batch, llm_ready=llm.configured):
    contests = repo.load_unclassified(conn)
    technologies, aliases = repo.load_technologies(conn)
    lookup = {name.lower(): name for name in technologies}
    lookup.update({alias.lower(): name for alias, name in aliases.items()})
    counts = {"by_rules": 0, "by_llm": 0, "failed": 0, "skipped": 0}
    pending = []
    for contest in contests:
        result = contest_rules.classify_by_rules(contest)
        if result is None:
            pending.append(contest)
            continue
        if _save(conn, repo, contest, result, technologies, lookup):
            counts["by_rules"] += 1
        else:
            counts["failed"] += 1
    if pending and not llm_ready():
        logger.warning("ANTHROPIC_API_KEY가 없어 개발 관련 후보 %d건의 분류를 건너뜁니다.", len(pending))
        counts["skipped"] = len(pending)
        return counts
    names = sorted(technologies)
    for start in range(0, len(pending), BATCH_SIZE):
        batch = pending[start:start + BATCH_SIZE]
        try:
            results = classify_batch(batch, names)
        except Exception:
            logger.exception("LLM 분류 호출에 실패했습니다.")
            counts["failed"] += len(batch)
            continue
        for index, contest in enumerate(batch):
            result = results.get(index)
            if result is None:
                counts["failed"] += 1
            elif _save(conn, repo, contest, result, technologies, lookup):
                counts["by_llm"] += 1
            else:
                counts["failed"] += 1
    return counts


def _save(conn, repo, contest, result, technologies, lookup):
    try:
        names = {lookup[name.lower()] for name in result["technologies"] if name.lower() in lookup}
        repo.save_classification(conn, contest["id"], result, [technologies[name] for name in sorted(names)])
        return True
    except Exception:
        conn.rollback()
        logger.exception("분류 결과 저장에 실패했습니다: %s", contest["id"])
        return False
