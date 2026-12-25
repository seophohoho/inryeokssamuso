from datetime import timedelta
from unittest.mock import patch

from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from rest_framework.test import APIClient, APITestCase

from accounts import services
from accounts.cookies import ACCESS_COOKIE, REFRESH_COOKIE
from accounts.models import MattermostVerification, RefreshToken, User
from accounts.tokens import hash_verification_token, issue_access_token

PASSWORD = "correct-password-1"


class SingleSessionTest(APITestCase):
    def setUp(self):
        now = timezone.now()
        self.user = User(
            login_id="kim",
            nickname="kim",
            mattermost_username="kim",
            mattermost_verified_at=now,
            privacy_consented_at=now,
        )
        self.user.set_password(PASSWORD)
        self.user.save()

    def device(self):
        client = APIClient()
        response = client.post("/api/v1/auth/sessions", {"login_id": "kim", "password": PASSWORD}, format="json")
        self.assertEqual(response.status_code, 200)
        return client

    def me(self, client):
        return client.get("/api/v1/me").status_code

    def refresh(self, client):
        response = client.post("/api/v1/auth/tokens")
        return response.status_code, (response.data["error"] or {}).get("code")

    def without_session(self):
        client = APIClient()
        raw = services._issue_session(self.user, None)
        client.cookies[ACCESS_COOKIE] = raw.access_token
        client.cookies[REFRESH_COOKIE] = raw.refresh_token
        return client

    def test_new_login_ends_the_old_one_at_once(self):
        old = self.device()
        self.assertEqual(self.me(old), 200)
        new = self.device()
        self.assertEqual(self.me(old), 401)
        self.assertEqual(self.me(new), 200)

    def test_replaced_device_cannot_get_a_realtime_ticket(self):
        old = self.device()
        self.device()
        self.assertEqual(old.post("/api/v1/realtime/tickets").status_code, 401)

    def test_replaced_device_hears_why_and_leaves_the_new_one_alone(self):
        old = self.device()
        new = self.device()
        self.assertEqual(self.refresh(old), (401, "SESSION_REPLACED"))
        self.assertEqual(self.refresh(old), (401, "SESSION_REPLACED"))
        self.assertEqual(self.refresh(new), (200, None))
        self.assertEqual(self.me(new), 200)

    def test_token_rotated_before_the_new_login_also_leaves_the_new_one_alone(self):
        old = self.device()
        stolen = old.cookies[REFRESH_COOKIE].value
        self.assertEqual(self.refresh(old), (200, None))
        new = self.device()
        thief = APIClient()
        thief.cookies[REFRESH_COOKIE] = stolen
        self.assertEqual(self.refresh(thief), (401, "SESSION_REPLACED"))
        self.assertEqual(self.refresh(new), (200, None))

    def test_reuse_within_the_same_login_still_ends_it(self):
        client = self.device()
        stolen = client.cookies[REFRESH_COOKIE].value
        self.assertEqual(self.refresh(client), (200, None))
        thief = APIClient()
        thief.cookies[REFRESH_COOKIE] = stolen
        self.assertEqual(self.refresh(thief), (401, "REFRESH_INVALID"))
        self.assertEqual(self.refresh(client), (401, "REFRESH_INVALID"))

    def test_refreshing_keeps_the_same_login(self):
        client = self.device()
        before = User.objects.get(pk=self.user.pk).session_id
        for _ in range(3):
            self.assertEqual(self.refresh(client), (200, None))
        self.assertEqual(self.me(client), 200)
        self.assertEqual(User.objects.get(pk=self.user.pk).session_id, before)
        self.assertEqual(set(RefreshToken.objects.values_list("session_id", flat=True)), {before})

    def test_token_issued_while_another_login_finishes_is_refused(self):
        old = self.device()
        stale = User.objects.get(pk=self.user.pk)
        with patch("accounts.services.selectors.get_active_user", return_value=stale):
            new = self.device()
            RefreshToken.objects.filter(session_id=stale.session_id).update(revoked_at=None)
            self.assertEqual(self.refresh(old), (200, None))
        self.assertEqual(self.me(old), 401)
        self.assertEqual(self.refresh(old), (401, "SESSION_REPLACED"))
        self.assertEqual(self.me(new), 200)

    def test_logins_from_before_the_change_stay_until_the_next_login(self):
        old = self.without_session()
        self.assertEqual(self.me(old), 200)
        self.assertEqual(self.refresh(old), (200, None))
        self.assertEqual(self.me(old), 200)
        new = self.device()
        self.assertEqual(self.me(old), 401)
        self.assertEqual(self.refresh(old), (401, "SESSION_REPLACED"))
        self.assertEqual(self.me(new), 200)

    def test_late_refresh_of_another_tab_does_not_erase_the_new_login(self):
        browser = self.device()
        before = browser.cookies[REFRESH_COOKIE].value
        browser.post("/api/v1/auth/sessions", {"login_id": "kim", "password": PASSWORD}, format="json")
        other_tab = APIClient()
        other_tab.cookies[REFRESH_COOKIE] = before
        response = other_tab.post("/api/v1/auth/tokens")
        self.assertEqual(response.data["error"]["code"], "SESSION_REPLACED")
        self.assertFalse(response.cookies.keys() & {ACCESS_COOKIE, REFRESH_COOKIE})
        self.assertEqual(self.me(browser), 200)

    def test_resetting_the_password_ends_every_login_at_once(self):
        intruder = self.device()
        now = timezone.now()
        MattermostVerification.objects.create(
            mattermost_username="kim",
            code_hash="code",
            session_token_hash=hash_verification_token("reset-token"),
            purpose=MattermostVerification.Purpose.PASSWORD_RESET,
            expires_at=now + timedelta(minutes=5),
            verified_at=now,
        )
        services.reset_password(verification_token="reset-token", new_password="new-password-1")
        RefreshToken.objects.update(revoked_at=None)
        self.assertEqual(self.me(intruder), 401)
        self.assertEqual(self.refresh(intruder)[0], 401)

    def test_failed_login_does_not_end_the_current_one(self):
        client = self.device()
        response = APIClient().post("/api/v1/auth/sessions", {"login_id": "kim", "password": "wrong"}, format="json")
        self.assertEqual(response.status_code, 401)
        self.assertEqual(self.me(client), 200)
        self.assertEqual(self.refresh(client), (200, None))

    def test_logging_out_of_a_replaced_device_leaves_the_new_one_alone(self):
        old = self.device()
        new = self.device()
        self.assertEqual(old.delete("/api/v1/auth/sessions/current").status_code, 200)
        self.assertEqual(self.me(new), 200)
        self.assertEqual(self.refresh(new), (200, None))

    def test_expired_refresh_token_asks_for_login(self):
        client = self.device()
        RefreshToken.objects.update(expires_at=timezone.now() - timedelta(seconds=1))
        self.assertEqual(self.refresh(client), (401, "REFRESH_INVALID"))

    def test_checking_the_login_adds_no_query(self):
        client = APIClient()
        client.cookies[ACCESS_COOKIE] = issue_access_token(self.user.pk, None)
        with CaptureQueriesContext(connection) as queries:
            client.get("/api/v1/me")
        self.assertEqual(sum('FROM "users"' in query["sql"] for query in queries), 1)
