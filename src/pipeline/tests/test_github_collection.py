import logging
import unittest
from datetime import date

from collectors import github, github_collection, github_repository, repository

REPOSITORY = {
    "id": 1,
    "name": "books",
    "description": None,
    "language": "Python",
    "topics": ["django"],
    "html_url": "https://github.com/kim/books",
    "pushed_at": None,
    "fork": False,
    "archived": False,
}
CALENDAR = {"weeks": [{"contributionDays": [{"date": "2026-12-12", "contributionCount": 2}]}]}


def account(id_, login=None, github_user_id=None):
    return {
        "id": id_,
        "user_id": f"user-{id_}",
        "login": login or id_,
        "github_user_id": github_user_id,
        "consented_at": "2026-12-15",
    }


class FakeCursor:
    def __init__(self, conn):
        self.conn = conn

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def execute(self, sql, params=None):
        self.conn.executed.append((sql, params))


class FakeConn:
    def __init__(self):
        self.executed = []
        self.rollbacks = 0

    def cursor(self):
        return FakeCursor(self)

    def commit(self):
        pass

    def rollback(self):
        self.rollbacks += 1

    def finished(self):
        return {params[-1]: (params[0], params[4]) for _, params in self.executed}


class FakeClient:
    def __init__(self, errors=None, repositories=None):
        self.errors = errors or {}
        self.repositories = [REPOSITORY] if repositories is None else repositories
        self.calls = []

    def fetch_user(self, login, github_user_id):
        self.calls.append((login, github_user_id))
        if login in self.errors:
            raise self.errors[login]
        return {"id": github_user_id or 10, "login": login}

    def fetch_repositories(self, login):
        return self.repositories

    def fetch_calendar(self, login):
        if f"{login}:calendar" in self.errors:
            raise self.errors[f"{login}:calendar"]
        return CALENDAR


class FakeRepo:
    def __init__(self, accounts, save_errors=None):
        self.accounts = accounts
        self.save_errors = save_errors or {}
        self.saved = {}
        self.events = []
        self.targets = None

    def close_stale_runs(self, conn, message):
        self.events.append("close")
        return 0

    def load_targets(self, conn, account_id, since):
        self.events.append("load")
        self.targets = (account_id, since)
        return self.accounts

    def start_run(self, conn, account_id):
        self.events.append(account_id)
        return f"run-{account_id}"

    def save_account(self, conn, run_id, item, *values):
        if item["id"] in self.save_errors:
            raise self.save_errors[item["id"]]
        self.saved[item["id"]] = values


def run(repo, client=None, conn=None, **kwargs):
    return github_collection.collect(
        conn or FakeConn(),
        client=client or FakeClient(),
        repo=repo,
        load_technologies=lambda conn: ({"Python": "t1", "Django": "t2"}, {}),
        **kwargs,
    )


class CollectTest(unittest.TestCase):
    def setUp(self):
        logging.disable(logging.CRITICAL)
        self.addCleanup(logging.disable, logging.NOTSET)

    def test_saves_everything_of_an_account_at_once(self):
        repo = FakeRepo([account("kim")])
        result = run(repo, account_id="kim", since="start")
        self.assertEqual(result, {"accounts": 1, "succeeded": 1, "rejected": 0})
        self.assertEqual(repo.targets, ("kim", "start"))
        user, raw_items, repositories, seen, contributions, profile_technology_ids, counts = repo.saved["kim"]
        self.assertEqual(user, {"id": 10, "login": "kim"})
        self.assertEqual(
            set(raw_items),
            {
                (github_repository.USER, "10"),
                (github_repository.REPOSITORY, "1"),
                (github_repository.CONTRIBUTION_CALENDAR, "calendar"),
            },
        )
        self.assertEqual(repositories[0]["technology_ids"], ["t1", "t2"])
        self.assertEqual(seen, [1])
        self.assertEqual(contributions, {date(2026, 12, 12): 2})
        self.assertEqual(profile_technology_ids, ["t1", "t2"])
        self.assertEqual(counts, (1, 1, 0))

    def test_forked_and_archived_repositories_add_nothing_to_the_profile(self):
        repo = FakeRepo([account("kim")])
        repositories = [
            {**REPOSITORY, "id": 1, "language": None, "topics": []},
            {**REPOSITORY, "id": 2, "language": "Python", "topics": [], "fork": True},
            {**REPOSITORY, "id": 3, "language": None, "topics": ["django"], "archived": True},
        ]
        run(repo, FakeClient(repositories=repositories))
        _, _, saved, _, _, profile_technology_ids, _ = repo.saved["kim"]
        self.assertEqual([item["technology_ids"] for item in saved], [[], ["t1"], ["t2"]])
        self.assertEqual(profile_technology_ids, [])

    def test_stale_runs_are_closed_before_new_ones_start(self):
        repo = FakeRepo([account("kim")])
        run(repo)
        self.assertEqual(repo.events, ["close", "load", "kim"])

    def test_broken_repository_stays_visible_and_is_counted(self):
        repo = FakeRepo([account("kim")])
        run(repo, FakeClient(repositories=[REPOSITORY, {**REPOSITORY, "id": 2, "name": None}]))
        _, raw_items, repositories, seen, _, _, counts = repo.saved["kim"]
        self.assertEqual([item["github_repo_id"] for item in repositories], [1])
        self.assertEqual(seen, [1, 2])
        self.assertIn((github_repository.REPOSITORY, "2"), raw_items)
        self.assertEqual(counts, (2, 1, 1))

    def test_known_number_is_used(self):
        client = FakeClient()
        run(FakeRepo([account("kim", github_user_id=77)]), client)
        self.assertEqual(client.calls, [("kim", 77)])

    def test_calendar_failure_saves_nothing(self):
        repo = FakeRepo([account("kim")])
        conn = FakeConn()
        with self.assertRaises(github_collection.CollectionIncomplete):
            run(repo, FakeClient({"kim:calendar": github.Unavailable()}), conn)
        self.assertEqual(repo.saved, {})
        self.assertEqual(
            conn.finished(), {"run-kim": (repository.FAILED, github_collection.UNAVAILABLE_MESSAGE)}
        )

    def test_permanent_failures_do_not_stop_others_or_retry(self):
        accounts = [account("gone"), account("denied"), account("taken"), account("changed"), account("kim")]
        repo = FakeRepo(
            accounts,
            {"taken": github_repository.AccountTaken(), "changed": github_repository.AccountChanged()},
        )
        conn = FakeConn()
        result = run(
            repo, FakeClient({"gone": github.AccountNotFound(), "denied": github.RequestRejected()}), conn
        )
        self.assertEqual(result, {"accounts": 5, "succeeded": 1, "rejected": 4})
        self.assertEqual(list(repo.saved), ["kim"])
        self.assertEqual(conn.rollbacks, 4)
        self.assertEqual({status for status, _ in conn.finished().values()}, {repository.FAILED})

    def test_stops_on_rejected_token_and_rate_limit(self):
        for error, message in [
            (github.CredentialRejected(), github_collection.CREDENTIAL_MESSAGE),
            (github.RateLimited(), github_collection.RATE_LIMIT_MESSAGE),
        ]:
            with self.subTest(message):
                repo = FakeRepo([account("first"), account("limited"), account("last")])
                conn = FakeConn()
                with self.assertRaises(github_collection.CollectionStopped):
                    run(repo, FakeClient({"limited": error}), conn)
                self.assertEqual(list(repo.saved), ["first"])
                self.assertNotIn("last", repo.events)
                self.assertEqual(conn.finished(), {"run-limited": (repository.FAILED, message)})

    def test_temporary_failure_continues_then_asks_for_retry(self):
        repo = FakeRepo([account("down"), account("kim")])
        with self.assertRaises(github_collection.CollectionIncomplete):
            run(repo, FakeClient({"down": github.Unavailable()}))
        self.assertEqual(list(repo.saved), ["kim"])

    def test_stops_when_failures_continue(self):
        names = [f"a{index}" for index in range(8)]
        repo = FakeRepo([account(name) for name in names])
        client = FakeClient({name: github.Unavailable() for name in names})
        with self.assertRaises(github_collection.CollectionIncomplete):
            run(repo, client)
        self.assertEqual(len(client.calls), github_collection.MAX_CONSECUTIVE_FAILURES)

    def test_unexpected_error_hides_details(self):
        conn = FakeConn()
        with self.assertRaises(github_collection.CollectionIncomplete):
            run(FakeRepo([account("kim")], {"kim": RuntimeError("password=1234")}), conn=conn)
        self.assertEqual(
            conn.finished(), {"run-kim": (repository.FAILED, github_collection.UNKNOWN_MESSAGE)}
        )

    def test_no_accounts(self):
        self.assertEqual(run(FakeRepo([])), {"accounts": 0, "succeeded": 0, "rejected": 0})


if __name__ == "__main__":
    unittest.main()
