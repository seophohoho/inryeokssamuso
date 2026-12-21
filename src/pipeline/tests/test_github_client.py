import io
import json
import unittest
import urllib.error
from email.message import Message
from unittest import mock

from collectors import github

USER = {
    "id": 10,
    "login": "example-kim",
    "type": "User",
    "name": "김예시",
    "email": "kim@example.com",
    "location": "Seoul",
}


def repo_payload(id_, **changes):
    return {
        "id": id_,
        "name": f"repo-{id_}",
        "description": None,
        "language": "Python",
        "topics": ["django"],
        "html_url": f"https://github.com/example-kim/repo-{id_}",
        "pushed_at": "2026-12-10T12:00:00Z",
        "fork": False,
        "archived": False,
        "private": False,
        "stargazers_count": 3,
        "owner": {"login": "example-kim"},
        **changes,
    }


def http_error(code, headers=None):
    message = Message()
    for key, value in (headers or {}).items():
        message[key] = value
    return urllib.error.HTTPError("https://api.github.com", code, "error", message, io.BytesIO(b"{}"))


class FakeResponse:
    def __init__(self, payload):
        self.body = payload if isinstance(payload, bytes) else json.dumps(payload).encode()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def read(self):
        return self.body


class ClientCase(unittest.TestCase):
    def setUp(self):
        env = mock.patch.dict("os.environ", {"GITHUB_TOKEN": "secret-token"})
        env.start()
        self.addCleanup(env.stop)
        patcher = mock.patch("collectors.github.urllib.request.urlopen")
        self.urlopen = patcher.start()
        self.addCleanup(patcher.stop)

    def respond(self, *payloads):
        self.urlopen.side_effect = [
            item if isinstance(item, Exception) else FakeResponse(item) for item in payloads
        ]

    def urls(self):
        return [call.args[0].full_url for call in self.urlopen.call_args_list]


class FetchUserTest(ClientCase):
    def test_keeps_only_consented_fields(self):
        self.respond(USER)
        self.assertEqual(github.fetch_user("example-kim"), {"id": 10, "login": "example-kim"})
        self.assertEqual(self.urls(), ["https://api.github.com/users/example-kim"])

    def test_uses_number_when_known(self):
        self.respond({**USER, "login": "renamed-kim"})
        self.assertEqual(github.fetch_user("example-kim", 10)["login"], "renamed-kim")
        self.assertEqual(self.urls(), ["https://api.github.com/user/10"])

    def test_organization_is_not_an_account(self):
        self.respond({**USER, "type": "Organization"})
        with self.assertRaises(github.AccountNotFound):
            github.fetch_user("example-org")


class FetchRepositoriesTest(ClientCase):
    def test_reads_every_page(self):
        first = [repo_payload(id_) for id_ in range(github.PAGE_SIZE)]
        self.respond(first, [repo_payload(1000)])
        repositories = github.fetch_repositories("example-kim")
        self.assertEqual(len(repositories), github.PAGE_SIZE + 1)
        self.assertEqual([url[-7:] for url in self.urls()], ["&page=1", "&page=2"])

    def test_drops_private_repositories_and_extra_fields(self):
        self.respond([repo_payload(1), repo_payload(2, private=True)])
        repositories = github.fetch_repositories("example-kim")
        self.assertEqual([item["id"] for item in repositories], [1])
        self.assertEqual(set(repositories[0]), set(github.REPOSITORY_FIELDS))

    def test_broken_second_page_fails_whole_resource(self):
        self.respond([repo_payload(id_) for id_ in range(github.PAGE_SIZE)], http_error(502))
        with self.assertRaises(github.Unavailable):
            github.fetch_repositories("example-kim")


class FetchCalendarTest(ClientCase):
    def test_returns_weeks(self):
        weeks = [{"contributionDays": [{"date": "2026-12-10", "contributionCount": 3}]}]
        self.respond(
            {"data": {"user": {"contributionsCollection": {"contributionCalendar": {"weeks": weeks}}}}}
        )
        self.assertEqual(github.fetch_calendar("example-kim"), {"weeks": weeks})

    def test_errors_in_ok_response_are_failures(self):
        cases = {
            "NOT_FOUND": github.AccountNotFound,
            "RATE_LIMITED": github.RateLimited,
            "FORBIDDEN": github.RequestRejected,
            "SOMETHING": github.Unavailable,
        }
        for type_, expected in cases.items():
            with self.subTest(type_):
                self.respond({"data": {"user": None}, "errors": [{"type": type_}]})
                with self.assertRaises(expected):
                    github.fetch_calendar("example-kim")

    def test_missing_user_and_broken_shape(self):
        self.respond({"data": {"user": None}})
        with self.assertRaises(github.AccountNotFound):
            github.fetch_calendar("example-kim")
        self.respond({"data": {"user": {}}})
        with self.assertRaises(github.Unavailable):
            github.fetch_calendar("example-kim")


class ErrorTest(ClientCase):
    def test_status_codes(self):
        cases = [
            (http_error(401), github.CredentialRejected),
            (http_error(404), github.AccountNotFound),
            (http_error(403), github.RequestRejected),
            (http_error(403, {"X-RateLimit-Remaining": "12"}), github.RequestRejected),
            (http_error(403, {"X-RateLimit-Remaining": "0"}), github.RateLimited),
            (http_error(403, {"Retry-After": "60"}), github.RateLimited),
            (http_error(429), github.RateLimited),
            (http_error(503), github.Unavailable),
            (urllib.error.URLError("down"), github.Unavailable),
            (TimeoutError(), github.Unavailable),
            (b"<html>", github.Unavailable),
        ]
        for response, expected in cases:
            with self.subTest(response=response):
                self.respond(response)
                with self.assertRaises(expected):
                    github.fetch_user("example-kim")

    def test_missing_token_never_calls_github(self):
        with mock.patch.dict("os.environ", {"GITHUB_TOKEN": ""}):
            with self.assertRaises(github.CredentialRejected):
                github.fetch_user("example-kim")
        self.urlopen.assert_not_called()

    def test_token_is_not_in_messages(self):
        self.respond(http_error(401))
        with self.assertRaises(github.CredentialRejected) as caught:
            github.fetch_user("example-kim")
        self.assertNotIn("secret-token", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
