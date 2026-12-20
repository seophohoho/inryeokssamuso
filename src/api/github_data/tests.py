import json
import logging
import urllib.error
import urllib.parse
from datetime import timedelta
from unittest import mock

from cryptography.fernet import Fernet
from django.core import signing
from django.test import SimpleTestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient, APITestCase

from accounts import services as account_services
from accounts.models import User
from collection.models import CollectionRun
from common.exceptions import ApiError
from github_data import airflow, crypto, oauth, services
from github_data.models import GithubAccount, GithubAuthorization, GithubDailyContribution, GithubRepository
from profiles.models import Profile

PATH = "/api/v1/me/github"
START_PATH = f"{PATH}/oauth/start"
CALLBACK_PATH = f"{PATH}/oauth/callback"
AUTHORIZATION_PATH = "/api/v1/me/github/authorization"
OAUTH = {
    "GITHUB_OAUTH_CLIENT_ID": "client",
    "GITHUB_OAUTH_CLIENT_SECRET": "secret",
    "GITHUB_OAUTH_REDIRECT_URI": "http://localhost:8000/github/connected",
    "GITHUB_TOKEN_ENCRYPTION_KEY": Fernet.generate_key().decode(),
}


def make_user(name):
    now = timezone.now()
    user = User.objects.create(
        login_id=name, nickname=name, mattermost_username=name, mattermost_verified_at=now, privacy_consented_at=now
    )
    Profile.objects.create(user=user, participation_status=Profile.ParticipationStatus.SEEKING)
    return user


@override_settings(**OAUTH)
class GithubCase(APITestCase):
    def setUp(self):
        self.user = make_user("kim")
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)
        self.request_collection = self.patch("github_data.airflow.request_collection")
        self.exchange_code = self.patch("github_data.oauth.exchange_code", return_value="token")
        self.fetch_viewer = self.patch(
            "github_data.oauth.fetch_viewer", return_value={"github_user_id": 10, "login": "example-kim"}
        )
        self.revoke_grant = self.patch("github_data.oauth.revoke_grant")

    def patch(self, target, **kwargs):
        patcher = mock.patch(target, **kwargs)
        self.addCleanup(patcher.stop)
        return patcher.start()

    def pend(self, github_user_id=10, login="example-kim", user=None, token="token", minutes=30):
        pending, _ = GithubAuthorization.objects.update_or_create(
            user=user or self.user,
            defaults={
                "github_user_id": github_user_id,
                "login": login,
                "access_token_encrypted": crypto.encrypt(token),
                "expires_at": timezone.now() + timedelta(minutes=minutes),
            },
        )
        return pending

    def confirm(self, user=None):
        with self.captureOnCommitCallbacks(execute=True):
            services.confirm_authorization(user or self.user)

    def link(self, github_user_id=10, login="example-kim", user=None, token="token"):
        self.pend(github_user_id, login, user, token)
        self.confirm(user)
        return GithubAccount.objects.get(user=user or self.user)

    def disconnect(self):
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.delete(PATH)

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
        calls = [("get", PATH), ("delete", PATH), ("post", START_PATH), ("post", CALLBACK_PATH)]
        for method, path in [*calls, ("get", AUTHORIZATION_PATH)]:
            self.assert_error(getattr(APIClient(), method)(path), 401, "AUTH_REQUIRED")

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


class StartTest(GithubCase):
    def test_returns_authorize_address(self):
        response = self.client.post(START_PATH)
        self.assertEqual(response.status_code, 200, response.data)
        url = urllib.parse.urlsplit(response.data["data"]["authorize_url"])
        query = dict(urllib.parse.parse_qsl(url.query))
        self.assertEqual((url.netloc, url.path), ("github.com", "/login/oauth/authorize"))
        self.assertEqual(query["client_id"], "client")
        self.assertEqual(query["redirect_uri"], OAUTH["GITHUB_OAUTH_REDIRECT_URI"])
        self.assertNotIn("scope", query)
        self.assertEqual(
            signing.loads(query["state"], salt=services.STATE_SALT)["user_id"], str(self.user.pk)
        )

    def test_removes_expired_authorizations(self):
        self.pend(user=make_user("lee"), minutes=-1)
        alive = self.pend(github_user_id=11, user=make_user("park"))
        self.client.post(START_PATH)
        self.assertEqual(list(GithubAuthorization.objects.values_list("pk", flat=True)), [alive.pk])

    @override_settings(GITHUB_OAUTH_CLIENT_SECRET="")
    def test_missing_setting(self):
        self.assert_error(self.client.post(START_PATH), 503, "GITHUB_UNAVAILABLE")


class CallbackTest(GithubCase):
    def state(self, user=None):
        return signing.dumps({"user_id": str((user or self.user).pk), "nonce": "n"}, salt=services.STATE_SALT)

    def callback(self, state=None, code="code"):
        return self.client.post(CALLBACK_PATH, {"code": code, "state": state or self.state()}, format="json")

    def test_keeps_the_result_until_saved(self):
        response = self.callback()
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["data"]["login"], "example-kim")
        self.exchange_code.assert_called_once_with("code")
        pending = GithubAuthorization.objects.get(user=self.user)
        self.assertNotEqual(pending.access_token_encrypted, "token")
        self.assertEqual(crypto.decrypt(pending.access_token_encrypted), "token")
        self.assertFalse(GithubAccount.all_objects.exists())
        self.assertEqual(self.client.get(AUTHORIZATION_PATH).data["data"]["login"], "example-kim")

    def test_refuses_state_of_others(self):
        for state in ("forged", self.state(make_user("lee"))):
            self.assert_error(self.callback(state), 400, "GITHUB_AUTHORIZATION_REQUIRED")
        self.exchange_code.assert_not_called()
        self.assertFalse(GithubAuthorization.objects.exists())

    def test_refuses_old_state(self):
        state = self.state()
        with mock.patch("django.core.signing.time.time", return_value=timezone.now().timestamp() + 601):
            self.assert_error(self.callback(state), 400, "GITHUB_AUTHORIZATION_REQUIRED")

    def test_github_errors(self):
        logging.disable(logging.CRITICAL)
        self.addCleanup(logging.disable, logging.NOTSET)
        self.exchange_code.side_effect = oauth.OAuthRejected("bad_verification_code")
        self.assert_error(self.callback(), 400, "GITHUB_AUTHORIZATION_REQUIRED")
        self.exchange_code.side_effect = oauth.OAuthUnavailable("503")
        self.assert_error(self.callback(), 503, "GITHUB_UNAVAILABLE")
        self.assertFalse(GithubAuthorization.objects.exists())

    def test_account_of_another_user_is_rejected(self):
        self.link(user=make_user("lee"))
        self.assert_error(self.callback(), 409, "GITHUB_ALREADY_LINKED")
        self.assertFalse(GithubAuthorization.objects.exists())
        self.revoke_grant.assert_not_called()

    def test_without_authorization(self):
        self.assert_error(self.client.get(AUTHORIZATION_PATH), 404, "NOT_FOUND")
        self.pend(minutes=-1)
        self.assert_error(self.client.get(AUTHORIZATION_PATH), 404, "NOT_FOUND")


class ConfirmTest(GithubCase):
    def test_saves_and_requests_collection(self):
        account = self.link()
        self.assertEqual((account.login, account.github_user_id), ("example-kim", 10))
        self.assertEqual(crypto.decrypt(account.access_token_encrypted), "token")
        self.assertFalse(GithubAuthorization.objects.exists())
        self.request_collection.assert_called_once_with(account.pk)
        self.revoke_grant.assert_not_called()

    def test_missing_or_expired_authorization(self):
        for minutes in (None, -1):
            if minutes is not None:
                self.pend(minutes=minutes)
            with self.assertRaises(ApiError) as caught:
                self.confirm()
            self.assertEqual(caught.exception.error_code, "GITHUB_AUTHORIZATION_REQUIRED")
        self.assertFalse(GithubAccount.all_objects.exists())

    def test_renamed_account_keeps_data(self):
        self.collected(self.link())
        account = self.link(login="renamed-kim")
        self.assertEqual(account.login, "renamed-kim")
        self.assertIsNotNone(account.last_synced_at)
        self.assertEqual(GithubRepository.objects.filter(github_account=account).count(), 1)
        self.revoke_grant.assert_not_called()

    def test_other_account_replaces_data_and_revokes_old_token(self):
        repository = self.collected(self.link(token="old"))
        account = self.link(github_user_id=11, login="other-kim", token="new")
        self.assertIsNone(account.last_synced_at)
        self.assertIsNotNone(GithubRepository.all_objects.get(pk=repository.pk).deleted_at)
        self.revoke_grant.assert_called_once_with("old")

    def test_account_taken_meanwhile_is_rejected(self):
        self.pend()
        self.link(user=make_user("lee"))
        with self.assertRaises(ApiError) as caught:
            self.confirm()
        self.assertEqual(caught.exception.error_code, "GITHUB_ALREADY_LINKED")
        self.assertFalse(GithubAccount.all_objects.filter(user=self.user).exists())


class DisconnectTest(GithubCase):
    def test_hides_data_and_revokes(self):
        repository = self.collected(self.link())
        before = Profile.objects.get(user=self.user).updated_at
        response = self.disconnect()
        self.assertEqual((response.status_code, response.data["data"]), (200, None))
        self.assert_error(self.client.get(PATH), 404, "NOT_FOUND")
        self.assertIsNotNone(GithubRepository.all_objects.get(pk=repository.pk).deleted_at)
        self.assertEqual(GithubDailyContribution.objects.count(), 3)
        self.assertIsNone(GithubAccount.all_objects.get(user=self.user).access_token_encrypted)
        self.assertGreater(Profile.objects.get(user=self.user).updated_at, before)
        self.revoke_grant.assert_called_once_with("token")
        self.assertEqual(self.link(user=make_user("lee")).github_user_id, 10)

    def test_failed_revoke_still_disconnects(self):
        logging.disable(logging.CRITICAL)
        self.addCleanup(logging.disable, logging.NOTSET)
        self.link()
        self.revoke_grant.side_effect = oauth.OAuthUnavailable("503")
        self.assertEqual(self.disconnect().status_code, 200)
        self.assertFalse(GithubAccount.objects.exists())

    def test_drops_waiting_authorization(self):
        self.link(token="linked")
        self.pend(token="again")
        self.disconnect()
        self.assertFalse(GithubAuthorization.objects.exists())
        self.revoke_grant.assert_called_once_with("linked")

    def test_revokes_waiting_authorization_of_other_account(self):
        self.link(token="linked")
        self.pend(github_user_id=11, token="other")
        self.disconnect()
        self.assertEqual([call.args[0] for call in self.revoke_grant.call_args_list], ["linked", "other"])

    def test_not_linked(self):
        before = Profile.objects.get(user=self.user).updated_at
        self.assert_error(self.disconnect(), 404, "NOT_FOUND")
        self.assertEqual(Profile.objects.get(user=self.user).updated_at, before)

    def test_linking_again_starts_empty(self):
        self.collected(self.link())
        self.disconnect()
        self.link()
        data = self.client.get(PATH).data["data"]
        self.assertEqual(
            (data["sync_status"], data["last_synced_at"], data["repository_count"], data["total_contributions"]),
            ("PENDING", None, 0, 0),
        )


class WithdrawTest(GithubCase):
    def test_disconnects_and_revokes(self):
        self.user.set_password("password-1234")
        self.user.save()
        self.link()
        with self.captureOnCommitCallbacks(execute=True):
            account_services.withdraw(self.user, "password-1234")
        account = GithubAccount.all_objects.get(user=self.user)
        self.assertIsNotNone(account.deleted_at)
        self.assertIsNone(account.access_token_encrypted)
        self.revoke_grant.assert_called_once_with("token")


@override_settings(**OAUTH)
class OAuthRequestTest(SimpleTestCase):
    def setUp(self):
        patcher = mock.patch("github_data.oauth.urllib.request.urlopen")
        self.urlopen = patcher.start()
        self.addCleanup(patcher.stop)

    def sent(self):
        return self.urlopen.call_args.args[0]

    def test_exchanges_code(self):
        self.urlopen.return_value = FakeResponse({"access_token": "token"})
        self.assertEqual(oauth.exchange_code("code"), "token")
        body = dict(urllib.parse.parse_qsl(self.sent().data.decode()))
        self.assertEqual((body["client_id"], body["client_secret"], body["code"]), ("client", "secret", "code"))

    def test_refused_code(self):
        self.urlopen.return_value = FakeResponse({"error": "bad_verification_code"})
        with self.assertRaises(oauth.OAuthRejected):
            oauth.exchange_code("code")

    def test_reads_the_viewer(self):
        self.urlopen.return_value = FakeResponse({"id": 10, "login": "example-kim"})
        self.assertEqual(oauth.fetch_viewer("token"), {"github_user_id": 10, "login": "example-kim"})
        self.assertEqual(self.sent().get_header("Authorization"), "Bearer token")

    def test_revokes_the_grant(self):
        self.urlopen.return_value = FakeResponse(None)
        oauth.revoke_grant("token")
        request = self.sent()
        self.assertEqual(
            (request.get_method(), request.full_url), ("DELETE", "https://api.github.com/applications/client/grant")
        )
        self.assertTrue(request.get_header("Authorization").startswith("Basic "))
        self.assertEqual(json.loads(request.data), {"access_token": "token"})

    def test_failures(self):
        for error in (urllib.error.URLError("down"), TimeoutError(), ValueError()):
            with self.subTest(error=error):
                self.urlopen.side_effect = error
                with self.assertRaises(oauth.OAuthUnavailable):
                    oauth.exchange_code("code")


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def read(self):
        return b"" if self.payload is None else json.dumps(self.payload).encode()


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
