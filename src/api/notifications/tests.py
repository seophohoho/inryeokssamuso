import http.client
import io
import urllib.error
import uuid
from unittest import mock

from django.db import OperationalError
from django.test import SimpleTestCase, TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient, APITestCase

from accounts.models import User
from notifications import mattermost, messages, services
from notifications.models import NotificationLog
from profiles.models import Profile
from recruitment.models import RecruitmentPost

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
    def assert_message(self, text, *lines):
        heading = ["## [ 📮 인력싸무소 ]", "#### 인력싸무소에서 연락드립니다. 👋", ""]
        self.assertEqual(text.split("\n"), [*heading, *lines])

    def test_names_cannot_leave_their_code_marks(self):
        self.assert_message(
            messages.post_contact("k`im\n# hi", "kim_mm", "제목`\n@all"),
            "🙌 `k'im # hi`(@kim_mm)님이 `제목' @all` 모집글을 보고 **함께 팀을 하고 싶어 합니다.**",
            "💌 관심이 있으면 답장해 주세요.",
        )
        self.assert_message(
            messages.post_receipt("l`ee\n# hi", "lee_mm", "제목`\n@all"),
            "✅ `l'ee # hi`(@lee_mm)님에게 `제목' @all` 모집글로 **연락을 보냈습니다.**",
        )

    def test_student_message_says_who_sent_it(self):
        self.assert_message(
            messages.student_contact("kim", "kim_mm"),
            "🙌 `kim`(@kim_mm)님이 **함께 팀을 하고 싶어 합니다.**",
            "💌 관심이 있으면 답장해 주세요.",
        )

    def test_student_receipt_says_who_got_it(self):
        self.assert_message(
            messages.student_receipt("lee", "lee_mm"),
            "✅ `lee`(@lee_mm)님에게 **연락을 보냈습니다.**",
        )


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
        return services.open_log(NotificationLog.Kind.CONTACT, user)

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


class ContactCase(APITestCase):
    def setUp(self):
        patcher = mock.patch.object(mattermost, "send_direct_message")
        self.send = patcher.start()
        self.addCleanup(patcher.stop)
        self.sender = make_user("sender")
        self.receiver = make_user("receiver")
        self.profile = Profile.objects.create(user=self.receiver, participation_status="SEEKING")
        self.post = self.make_post()

    def make_post(self, **values):
        defaults = {"author": self.receiver, "kind": "OTHER", "title": "교육 서비스", "description": "", "status": "OPEN"}
        return RecruitmentPost.objects.create(**{**defaults, **values})

    def fail_receipts(self):
        def send(username, text):
            if username == "sender":
                raise mattermost.MattermostUnavailable("timed out")

        self.send.side_effect = send

    def contact(self, path, user=None):
        client = APIClient()
        client.force_authenticate(user=user or self.sender)
        return client.post(f"/api/v1/{path}/contacts")

    def contact_post(self, post=None, user=None):
        return self.contact(f"recruitment-posts/{(post or self.post).pk}", user)

    def contact_student(self, student=None, user=None):
        return self.contact(f"students/{(student or self.receiver).pk}", user)

    def assert_error(self, response, status, code):
        self.assertEqual((response.status_code, response.data["error"]["code"]), (status, code))
        self.assertIsNone(response.data["data"])


class PostContactTest(ContactCase):
    def test_author_gets_a_message_that_says_who_to_answer(self):
        response = self.contact_post()
        self.assertEqual(
            (response.status_code, response.data["data"]),
            (201, {"notification_status": "SENT", "receipt_status": "SENT"}),
        )
        username, text = self.send.call_args_list[0].args
        self.assertEqual(username, "receiver")
        for part in ("`sender`", "`교육 서비스`", "(@sender)"):
            self.assertIn(part, text)
        log = NotificationLog.objects.get()
        self.assertEqual(
            (log.kind, log.status, log.sender, log.recipient, log.recruitment_post),
            ("CONTACT", "SENT", self.sender, self.receiver, self.post),
        )

    def test_sender_gets_a_receipt_after_the_author(self):
        self.contact_post()
        self.assertEqual([call.args[0] for call in self.send.call_args_list], ["receiver", "sender"])
        for part in ("`receiver`", "`교육 서비스`", "(@receiver)"):
            self.assertIn(part, self.send.call_args.args[1])
        log = NotificationLog.objects.get()
        self.assertEqual((log.receipt_status, log.receipt_error_message), ("SENT", None))

    def test_failed_receipt_does_not_undo_the_contact(self):
        self.fail_receipts()
        response = self.contact_post()
        self.assertEqual(
            (response.status_code, response.data["data"]),
            (201, {"notification_status": "SENT", "receipt_status": "FAILED"}),
        )
        log = NotificationLog.objects.get()
        self.assertEqual(
            (log.status, log.error_message, log.receipt_status, log.receipt_error_message),
            ("SENT", None, "FAILED", "MattermostUnavailable: timed out"),
        )
        self.assert_error(self.contact_post(), 409, "ALREADY_CONTACTED")
        self.assertEqual(self.send.call_count, 2)

    def test_unrecorded_receipt_does_not_undo_the_contact(self):
        save = NotificationLog.save

        def lose_receipt(log, *args, **kwargs):
            if "receipt_status" in (kwargs.get("update_fields") or []):
                raise OperationalError("connection lost")
            return save(log, *args, **kwargs)

        with (
            mock.patch.object(NotificationLog, "save", lose_receipt),
            self.assertLogs("notifications.services", "ERROR"),
        ):
            response = self.contact_post()
        self.assertEqual(
            (response.status_code, response.data["data"]),
            (201, {"notification_status": "SENT", "receipt_status": "SENT"}),
        )
        log = NotificationLog.objects.get()
        self.assertEqual((log.status, log.receipt_status), ("SENT", None))

    def test_one_message_for_each_post(self):
        self.contact_post()
        self.assert_error(self.contact_post(), 409, "ALREADY_CONTACTED")
        self.assertEqual(self.contact_post(self.make_post(title="다른 글")).status_code, 201)
        self.assertEqual(self.contact_post(user=make_user("other")).status_code, 201)
        self.assertEqual(self.send.call_count, 6)

    def test_failed_message_is_recorded_and_can_be_sent_again(self):
        self.send.side_effect = mattermost.MattermostUnavailable("timed out")
        self.assert_error(self.contact_post(), 503, "MATTERMOST_UNAVAILABLE")
        self.send.assert_called_once()
        log = NotificationLog.objects.get()
        self.assertEqual((log.status, log.receipt_status), ("FAILED", None))
        self.send.side_effect = None
        self.assertEqual(self.contact_post().status_code, 201)

    def test_message_left_pending_still_counts(self):
        services.open_log("CONTACT", self.receiver, sender=self.sender, recruitment_post=self.post)
        self.assert_error(self.contact_post(), 409, "ALREADY_CONTACTED")

    def test_refused_posts(self):
        deleted = self.make_post()
        deleted.delete()
        orphan = self.make_post(author=make_user("gone", deleted_at=timezone.now()))
        for post, user, status, code in [
            (self.post, self.receiver, 400, "OWN_POST"),
            (self.make_post(status="CLOSED"), None, 409, "POST_CLOSED"),
            (deleted, None, 404, "NOT_FOUND"),
            (orphan, None, 404, "NOT_FOUND"),
        ]:
            with self.subTest(code=code):
                self.assert_error(self.contact_post(post, user), status, code)
        self.send.assert_not_called()
        self.assertFalse(NotificationLog.objects.exists())


class NamelessContactTest(ContactCase):
    def test_people_without_a_nickname_can_contact_and_be_contacted(self):
        type(self.sender).objects.update(nickname=None)
        self.sender.refresh_from_db()
        for send in (self.contact_post, self.contact_student):
            self.assertEqual(send().status_code, 201)
            contact, receipt = self.send.call_args_list[-2:]
            self.assertIn("`이름 없음`(@sender)", contact.args[1])
            self.assertIn("`이름 없음`(@receiver)", receipt.args[1])


class StudentContactTest(ContactCase):
    def test_student_gets_one_message_apart_from_posts(self):
        self.contact_post()
        self.assertEqual(self.contact_student().status_code, 201)
        contact, receipt = self.send.call_args_list[-2:]
        self.assertEqual((contact.args[0], receipt.args[0]), ("receiver", "sender"))
        self.assertIn("(@sender)", contact.args[1])
        self.assertIn("(@receiver)", receipt.args[1])
        self.assertIsNone(NotificationLog.objects.latest("created_at").recruitment_post)
        self.assert_error(self.contact_student(), 409, "ALREADY_CONTACTED")
        self.assertEqual(self.contact_student(user=make_user("other")).status_code, 201)

    def test_students_who_turned_proposals_off_are_left_alone(self):
        for status in ("IN_TEAM", "NOT_SEEKING"):
            Profile.objects.filter(pk=self.profile.pk).update(participation_status=status)
            self.assert_error(self.contact_student(), 409, "NOT_SEEKING")
        self.send.assert_not_called()

    def test_refused_students(self):
        self.assert_error(self.contact_student(self.sender), 400, "OWN_PROFILE")
        self.assert_error(self.contact_student(make_user("newcomer")), 404, "NOT_FOUND")
        self.assert_error(self.contact_student(make_user("gone", deleted_at=timezone.now())), 404, "NOT_FOUND")
        self.send.assert_not_called()

    def test_login_is_required(self):
        for path in ("recruitment-posts", "students"):
            response = APIClient().post(f"/api/v1/{path}/{uuid.uuid4()}/contacts")
            self.assertEqual((response.status_code, response.data["error"]["code"]), (401, "AUTH_REQUIRED"))
