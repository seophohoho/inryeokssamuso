import http.client
import io
import urllib.error
from unittest import mock

from django.test import SimpleTestCase, TestCase, override_settings
from django.utils import timezone

from accounts.models import User
from notifications import mattermost, messages, services
from notifications.models import NotificationLog

WEBHOOK = "http://mattermost.test/hooks/secret-key"


def make_user(name="receiver", **values):
    now = timezone.now()
    return User.objects.create(
        login_id=name,
        nickname=name,
        mattermost_username=name,
        mattermost_verified_at=now,
        privacy_consented_at=now,
        **values,
    )


class MessageTest(SimpleTestCase):
    def test_body_is_kept_inside_a_code_block(self):
        text = messages.join_request_arrived("kim", "교육 서비스", "첫 줄\n[링크](http://evil.test) @channel")
        self.assertEqual(
            text,
            "[인력싸무소] `kim` 님이 `교육 서비스` 글에 참여를 요청했습니다."
            "\n```\n첫 줄\n[링크](http://evil.test) @channel\n```",
        )

    def test_backticks_cannot_close_the_block(self):
        text = messages.join_proposal_arrived("k`im", "제목`\n@all", "```\n@all\n````")
        self.assertEqual(text.count("```"), 2)
        self.assertTrue(text.startswith("[인력싸무소] `k'im` 님이 `제목' @all` 팀에"))
        self.assertTrue(text.endswith("\n```"))

    def test_empty_message_adds_no_block(self):
        self.assertNotIn("```", messages.join_request_arrived("kim", "제목", None))

    def test_answers_say_the_result(self):
        self.assertIn("참여 요청을 수락했습니다", messages.join_request_answered("kim", "제목", True))
        self.assertIn("참여 요청을 거절했습니다", messages.join_request_answered("kim", "제목", False))
        self.assertIn("합류 제안을 수락했습니다", messages.join_proposal_answered("kim", "제목", True))
        self.assertIn("합류 제안을 거절했습니다", messages.join_proposal_answered("kim", "제목", False))


@override_settings(MATTERMOST_WEBHOOK_URL=WEBHOOK)
class MattermostTest(SimpleTestCase):
    def send(self, error=None):
        with mock.patch("urllib.request.urlopen", side_effect=error) as fake:
            fake.return_value = mock.MagicMock()
            mattermost.send_direct_message("kim", "hi")
        return fake

    def test_sends_to_the_username_with_a_timeout(self):
        call = self.send().call_args
        self.assertEqual(call.args[0].data, b'{"channel": "@kim", "text": "hi"}')
        self.assertEqual(call.kwargs["timeout"], 5)

    def test_unknown_account(self):
        for code in (400, 404):
            with self.assertRaises(mattermost.MattermostUserNotFound):
                self.send(urllib.error.HTTPError(WEBHOOK, code, "", {}, io.BytesIO()))

    def test_every_connection_failure_is_unavailable(self):
        for error in (
            urllib.error.HTTPError(WEBHOOK, 500, "", {}, io.BytesIO()),
            urllib.error.URLError("refused"),
            TimeoutError("timed out"),
            http.client.BadStatusLine("garbage"),
            http.client.InvalidURL(f"bad url {WEBHOOK}"),
        ):
            with self.assertRaises(mattermost.MattermostUnavailable) as caught:
                self.send(error)
            self.assertNotIn("secret-key", str(caught.exception))

    @override_settings(MATTERMOST_WEBHOOK_URL="")
    def test_missing_webhook_is_unavailable(self):
        with self.assertRaises(mattermost.MattermostUnavailable):
            mattermost.send_direct_message("kim", "hi")


class DeliverTest(TestCase):
    def open(self, user):
        return services.open_log(NotificationLog.Kind.JOIN_REQUEST, user)

    def test_log_starts_pending(self):
        log = self.open(make_user())
        log.refresh_from_db()
        self.assertEqual((log.status, log.attempt_count, log.sent_at), ("PENDING", 0, None))

    def test_success_is_recorded(self):
        log = self.open(make_user())
        with mock.patch.object(mattermost, "send_direct_message") as send:
            self.assertEqual(services.deliver(log, "hi"), "SENT")
        send.assert_called_once_with("receiver", "hi")
        log.refresh_from_db()
        self.assertEqual((log.status, log.attempt_count, log.error_message), ("SENT", 1, None))
        self.assertIsNotNone(log.sent_at)

    def test_failure_is_recorded_and_not_retried(self):
        for error in (mattermost.MattermostUnavailable("timed out"), mattermost.MattermostUserNotFound("404")):
            log = self.open(User.objects.first() or make_user())
            with mock.patch.object(mattermost, "send_direct_message", side_effect=error) as send:
                self.assertEqual(services.deliver(log, "hi"), "FAILED")
            self.assertEqual(send.call_count, 1)
            log.refresh_from_db()
            self.assertEqual((log.status, log.attempt_count, log.sent_at), ("FAILED", 1, None))
            self.assertEqual(log.error_message, f"{type(error).__name__}: {error}")

    def test_withdrawn_user_gets_nothing(self):
        log = self.open(make_user(deleted_at=timezone.now()))
        with mock.patch.object(mattermost, "send_direct_message") as send:
            self.assertEqual(services.deliver(log, "hi"), "FAILED")
        send.assert_not_called()
        log.refresh_from_db()
        self.assertEqual((log.status, log.attempt_count), ("FAILED", 0))
        self.assertEqual(log.error_message, "recipient has withdrawn")
