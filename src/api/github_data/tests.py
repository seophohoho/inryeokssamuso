import json
import logging
import urllib.error
from datetime import timedelta
from unittest import mock

from django.test import SimpleTestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient, APITestCase

from accounts.models import User
from collection.models import CollectionRun
from common.exceptions import ApiError
from github_data import airflow, services
from github_data.models import GithubAccount, GithubDailyContribution, GithubRepository
from profiles.models import Profile

PATH = "/api/v1/me/github"


def make_user(name):
    now = timezone.now()
    user = User.objects.create(
        login_id=name, nickname=name, mattermost_username=name, mattermost_verified_at=now, privacy_consented_at=now
    )
    Profile.objects.create(user=user, participation_status=Profile.ParticipationStatus.SEEKING)
    return user


class GithubCase(APITestCase):
    def setUp(self):
        self.user = make_user("kim")
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)
        patcher = mock.patch("github_data.airflow.request_collection")
        self.request_collection = patcher.start()
        self.addCleanup(patcher.stop)

    def put(self, login="example-kim", consent=True):
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.put(PATH, {"login": login, "consent": consent}, format="json")

    def link(self, github_user_id=10, login="example-kim", user=None):
        with self.captureOnCommitCallbacks(execute=True):
            services.link_account(user or self.user, {"login": login, "github_user_id": github_user_id})
        return GithubAccount.objects.get(user=user or self.user)

    def collected(self, account, repo_id=1):
        now = timezone.now()
        GithubAccount.objects.filter(pk=account.pk).update(last_synced_at=now)
        repository = GithubRepository.objects.create(
            github_account=account,
            github_repo_id=repo_id,
            name="books",
            html_url="https://github.com/example-kim/books",
            is_fork=False,
            is_archived=False,
        )
        for days, count in [(0, 3), (30, 4), (400, 100)]:
            GithubDailyContribution.objects.create(
                github_account=account,
                contributed_on=timezone.localdate() - timedelta(days=days),
                contribution_count=count,
                collected_at=now,
            )
        self.add_run(account, CollectionRun.Status.SUCCEEDED)
        return repository

    def add_run(self, account, status, started_at=None, message=None):
        return CollectionRun.objects.create(
            source=CollectionRun.Source.GITHUB,
            github_account=account,
            status=status,
            started_at=started_at or timezone.now(),
            fetched_count=0,
            saved_count=0,
            failed_count=0,
            error_message=message,
        )

    def assert_error(self, response, status, code):
        self.assertEqual(response.status_code, status, response.data)
        self.assertEqual(response.data["error"]["code"], code)


class ReadTest(GithubCase):
    def test_login_is_required(self):
        for method in ("get", "put", "delete"):
            self.assert_error(getattr(APIClient(), method)(PATH), 401, "AUTH_REQUIRED")

    def test_not_linked(self):
        self.assert_error(self.client.get(PATH), 404, "NOT_FOUND")

    def test_collected_account(self):
        self.collected(self.link())
        data = self.client.get(PATH).data["data"]
        self.assertEqual(data["login"], "example-kim")
        self.assertEqual(data["sync_status"], "SUCCEEDED")
        self.assertEqual(data["repository_count"], 1)
        self.assertEqual(data["total_contributions"], 7)
        self.assertIsNotNone(data["last_synced_at"])
        self.assertIsNone(data["error_message"])

    def test_status_follows_latest_run_after_consent(self):
        account = self.link()
        self.add_run(account, CollectionRun.Status.SUCCEEDED, account.consented_at - timedelta(hours=1))
        self.assertEqual(self.client.get(PATH).data["data"]["sync_status"], "PENDING")
        self.add_run(account, CollectionRun.Status.RUNNING)
        self.assertEqual(self.client.get(PATH).data["data"]["sync_status"], "COLLECTING")
        self.add_run(account, CollectionRun.Status.FAILED, message="GitHub 계정을 찾을 수 없습니다.")
        data = self.client.get(PATH).data["data"]
        self.assertEqual((data["sync_status"], data["error_message"]), ("FAILED", "GitHub 계정을 찾을 수 없습니다."))


class ConnectTest(GithubCase):
    def test_saves_and_requests_collection(self):
        response = self.put()
        self.assertEqual(response.status_code, 200, response.data)
        data = response.data["data"]
        self.assertEqual(
            (data["login"], data["sync_status"], data["last_synced_at"], data["repository_count"], data["total_contributions"]),
            ("example-kim", "PENDING", None, 0, 0),
        )
        account = GithubAccount.objects.get(user=self.user)
        self.assertIsNone(account.github_user_id)
        self.request_collection.assert_called_once_with(account.pk)

    def test_rejects_missing_consent_and_bad_login(self):
        self.assert_error(self.put(consent=False), 400, "CONSENT_REQUIRED")
        self.assert_error(self.client.put(PATH, {"login": "example-kim"}, format="json"), 400, "CONSENT_REQUIRED")
        self.assert_error(self.put(login="-bad-"), 400, "VALIDATION_ERROR")
        self.assertFalse(GithubAccount.all_objects.exists())
        self.request_collection.assert_not_called()

    def test_same_login_keeps_data(self):
        self.collected(self.link())
        data = self.put(login="Example-Kim").data["data"]
        self.assertEqual((data["sync_status"], data["repository_count"], data["total_contributions"]), ("PENDING", 1, 7))
        self.assertEqual(GithubAccount.objects.get(user=self.user).github_user_id, 10)

    def test_other_login_hides_old_data(self):
        repository = self.collected(self.link())
        before = Profile.objects.get(user=self.user).updated_at
        data = self.put(login="other-kim").data["data"]
        self.assertEqual(
            (data["last_synced_at"], data["repository_count"], data["total_contributions"]), (None, 0, 0)
        )
        self.assertIsNone(GithubAccount.objects.get(user=self.user).github_user_id)
        self.assertIsNotNone(GithubRepository.all_objects.get(pk=repository.pk).deleted_at)
        self.assertGreater(Profile.objects.get(user=self.user).updated_at, before)

    def test_failed_request_still_saves(self):
        self.request_collection.side_effect = RuntimeError("down")
        logging.disable(logging.CRITICAL)
        self.addCleanup(logging.disable, logging.NOTSET)
        self.assertEqual(self.put().data["data"]["sync_status"], "PENDING")


class LinkTest(GithubCase):
    def test_onboarding_link_requests_collection(self):
        account = self.link()
        self.request_collection.assert_called_once_with(account.pk)

    def test_renamed_account_keeps_data(self):
        self.collected(self.link())
        account = self.link(login="renamed-kim")
        self.assertEqual(account.login, "renamed-kim")
        self.assertIsNotNone(account.last_synced_at)
        self.assertEqual(GithubRepository.objects.filter(github_account=account).count(), 1)

    def test_account_of_another_user_is_rejected(self):
        self.link(user=make_user("lee"))
        self.request_collection.reset_mock()
        with self.assertRaises(ApiError) as caught:
            self.link()
        self.assertEqual(caught.exception.error_code, "GITHUB_ALREADY_LINKED")
        self.request_collection.assert_not_called()


class DisconnectTest(GithubCase):
    def test_hides_data_and_releases_number(self):
        repository = self.collected(self.link())
        before = Profile.objects.get(user=self.user).updated_at
        response = self.client.delete(PATH)
        self.assertEqual((response.status_code, response.data["data"]), (200, None))
        self.assert_error(self.client.get(PATH), 404, "NOT_FOUND")
        self.assertIsNotNone(GithubRepository.all_objects.get(pk=repository.pk).deleted_at)
        self.assertEqual(GithubDailyContribution.objects.count(), 3)
        self.assertGreater(Profile.objects.get(user=self.user).updated_at, before)
        self.assertEqual(self.link(user=make_user("lee")).github_user_id, 10)

    def test_not_linked(self):
        before = Profile.objects.get(user=self.user).updated_at
        self.assert_error(self.client.delete(PATH), 404, "NOT_FOUND")
        self.assertEqual(Profile.objects.get(user=self.user).updated_at, before)

    def test_linking_again_starts_empty(self):
        self.collected(self.link())
        self.client.delete(PATH)
        data = self.put().data["data"]
        self.assertEqual(
            (data["sync_status"], data["last_synced_at"], data["repository_count"], data["total_contributions"]),
            ("PENDING", None, 0, 0),
        )


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def read(self):
        return json.dumps(self.payload).encode()


@override_settings(AIRFLOW_API_URL="http://airflow:8080")
class AirflowTest(SimpleTestCase):
    def setUp(self):
        logging.disable(logging.CRITICAL)
        self.addCleanup(logging.disable, logging.NOTSET)
        patcher = mock.patch("github_data.airflow.urllib.request.urlopen")
        self.urlopen = patcher.start()
        self.addCleanup(patcher.stop)

    def test_triggers_the_dag_with_account(self):
        self.urlopen.side_effect = [FakeResponse({"access_token": "token"}), FakeResponse({})]
        self.assertTrue(airflow.request_collection("account-1"))
        token_request, run_request = [call.args[0] for call in self.urlopen.call_args_list]
        self.assertEqual((token_request.get_method(), token_request.full_url), ("GET", "http://airflow:8080/auth/token"))
        self.assertEqual(run_request.get_method(), "POST")
        self.assertEqual(run_request.full_url, "http://airflow:8080/api/v2/dags/github_collection/dagRuns")
        self.assertEqual(run_request.get_header("Authorization"), "Bearer token")
        self.assertEqual(
            json.loads(run_request.data), {"logical_date": None, "conf": {"github_account_id": "account-1"}}
        )

    def test_failures_are_not_raised(self):
        for error in (urllib.error.URLError("down"), TimeoutError(), ValueError()):
            with self.subTest(error=error):
                self.urlopen.side_effect = error
                self.assertFalse(airflow.request_collection("account-1"))

    @override_settings(AIRFLOW_API_URL="")
    def test_missing_address(self):
        self.assertFalse(airflow.request_collection("account-1"))
        self.urlopen.assert_not_called()
