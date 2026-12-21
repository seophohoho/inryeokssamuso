import logging

from collectors import github, github_repository, repository
from processors import github as github_processor
from processors import repository as processor_repository

logger = logging.getLogger(__name__)
MAX_CONSECUTIVE_FAILURES = 5
STALE_MESSAGE = "수집이 중간에 멈췄습니다."
CREDENTIAL_MESSAGE = "수집 설정에 문제가 있습니다."
RATE_LIMIT_MESSAGE = "GitHub 호출 한도가 차서 다음 수집으로 미뤘습니다."
UNAVAILABLE_MESSAGE = "GitHub에 연결하지 못했습니다."
UNKNOWN_MESSAGE = "수집에 실패했습니다."
REJECTED_MESSAGES = {
    github.AccountNotFound: "GitHub 계정을 찾을 수 없습니다.",
    github.RequestRejected: "GitHub이 이 계정의 조회를 거절했습니다.",
    github_repository.AccountTaken: "이미 다른 사용자가 연결한 GitHub 계정입니다.",
    github_repository.AccountChanged: "수집하는 동안 연동 정보가 바뀌어 저장하지 않았습니다.",
}


class CollectionStopped(Exception):
    pass


class CollectionIncomplete(Exception):
    pass


def collect(
    conn,
    account_id=None,
    since=None,
    client=github,
    repo=github_repository,
    load_technologies=processor_repository.load_technologies,
):
    stale = repo.close_stale_runs(conn, STALE_MESSAGE)
    if stale:
        logger.warning("끝나지 않은 수집 기록 %d건을 실패로 바꿨습니다.", stale)
    accounts = repo.load_targets(conn, account_id, since)
    lookup = github_processor.build_technology_lookup(*load_technologies(conn))
    result = {"accounts": len(accounts), "succeeded": 0, "rejected": 0}
    incomplete = consecutive = 0
    for account in accounts:
        run_id = repo.start_run(conn, account["id"])
        try:
            _collect_account(conn, run_id, account, lookup, client, repo)
        except github.CredentialRejected as error:
            _fail(conn, run_id, CREDENTIAL_MESSAGE)
            raise CollectionStopped("GitHub 토큰이 없거나 거부됐습니다.") from error
        except github.RateLimited as error:
            _fail(conn, run_id, RATE_LIMIT_MESSAGE)
            raise CollectionStopped("GitHub 호출 한도가 차서 남은 계정을 다음 수집으로 미룹니다.") from error
        except tuple(REJECTED_MESSAGES) as error:
            _fail(conn, run_id, REJECTED_MESSAGES[type(error)])
            result["rejected"] += 1
            consecutive = 0
        except Exception as error:
            logger.exception("계정 수집에 실패했습니다: %s", account["id"])
            unavailable = isinstance(error, github.Unavailable)
            _fail(conn, run_id, UNAVAILABLE_MESSAGE if unavailable else UNKNOWN_MESSAGE)
            incomplete += 1
            consecutive += 1
            if consecutive >= MAX_CONSECUTIVE_FAILURES:
                raise CollectionIncomplete(f"{consecutive}개 계정이 잇달아 실패해 멈췄습니다.") from error
        else:
            result["succeeded"] += 1
            consecutive = 0
    if incomplete:
        raise CollectionIncomplete(f"계정 {incomplete}개를 수집하지 못했습니다.")
    return result


def _collect_account(conn, run_id, account, lookup, client, repo):
    user = client.fetch_user(account["login"], account["github_user_id"])
    payloads = client.fetch_repositories(user["login"])
    calendar = client.fetch_calendar(user["login"])
    repositories, failed = github_processor.build_repositories(payloads)
    contributions = github_processor.build_contributions(calendar)
    for item in repositories:
        item["technology_ids"] = github_processor.match_technologies(item, lookup)
    seen = {item["id"]: item for item in payloads if isinstance(item.get("id"), int)}
    raw_items = {
        (github_repository.USER, str(user["id"])): user,
        (github_repository.CONTRIBUTION_CALENDAR, github_repository.CALENDAR_KEY): calendar,
        **{(github_repository.REPOSITORY, str(id_)): item for id_, item in seen.items()},
    }
    profile_technology_ids = github_processor.pick_profile_technologies(repositories)
    counts = (len(payloads), len(repositories), failed)
    repo.save_account(
        conn, run_id, account, user, raw_items, repositories, list(seen), contributions, profile_technology_ids, counts
    )


def _fail(conn, run_id, message):
    conn.rollback()
    repository.finish_run(conn, run_id, repository.FAILED, 0, 0, 0, message)
