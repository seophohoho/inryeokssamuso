import io
import logging
from types import SimpleNamespace
from unittest import mock

from django.test import SimpleTestCase, override_settings
from django.urls import path
from rest_framework.authentication import BaseAuthentication
from rest_framework.views import APIView

from common.exceptions import ApiError
from common.logs import UserFilter


class SignedIn(BaseAuthentication):
    def authenticate(self, request):
        return SimpleNamespace(pk="user-7", is_authenticated=True), None


class BrokenView(APIView):
    authentication_classes = [SignedIn]

    def get(self, request):
        raise RuntimeError("원인")


class AnonymousBrokenView(APIView):
    authentication_classes = []
    permission_classes = []

    def get(self, request):
        raise RuntimeError("원인")


class UnavailableView(APIView):
    authentication_classes = [SignedIn]

    def get(self, request):
        try:
            raise ConnectionRefusedError("연결 거부")
        except ConnectionRefusedError as error:
            raise ApiError("AI_UNAVAILABLE", "잠시 뒤 다시 시도해 주세요.", 503) from error


urlpatterns = [
    path("broken", BrokenView.as_view()),
    path("anonymous", AnonymousBrokenView.as_view()),
    path("unavailable", UnavailableView.as_view()),
]


@override_settings(ROOT_URLCONF=__name__)
class ErrorLogTest(SimpleTestCase):
    def setUp(self):
        self.client.raise_request_exception = False
        self.output = io.StringIO()
        handler = logging.getLogger("django").handlers[0]
        patcher = mock.patch.object(handler, "stream", self.output)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_unhandled_error_records_the_cause_the_path_and_the_user(self):
        self.assertEqual(500, self.client.get("/broken?keyword=비밀").status_code)

        text = self.output.getvalue()
        self.assertIn("ERROR django.request user=user-7 Internal Server Error: /broken\n", text)
        self.assertIn("Traceback", text)
        self.assertIn("RuntimeError: 원인", text)
        self.assertNotIn("비밀", text)
        self.assertNotIn("keyword", text)

    def test_error_without_a_user_is_still_recorded(self):
        self.client.get("/anonymous")

        self.assertIn("user=- Internal Server Error: /anonymous", self.output.getvalue())
        self.assertIn("RuntimeError: 원인", self.output.getvalue())

    def test_handled_server_error_records_the_original_cause_once(self):
        self.assertEqual(503, self.client.get("/unavailable").status_code)

        text = self.output.getvalue()
        self.assertEqual(1, text.count("user=user-7 Service Unavailable: /unavailable"))
        self.assertIn("ConnectionRefusedError: 연결 거부", text)

    def test_wrong_address_is_not_recorded(self):
        self.assertEqual(404, self.client.get("/nowhere").status_code)

        self.assertEqual("", self.output.getvalue())

    def test_unknown_host_is_not_recorded(self):
        self.assertEqual(400, self.client.get("/broken", headers={"host": "bot.example"}).status_code)

        self.assertEqual("", self.output.getvalue())


class UserFilterTest(SimpleTestCase):
    def record(self, **fields):
        record = logging.makeLogRecord(fields)
        self.assertTrue(UserFilter().filter(record))
        return record

    def test_given_user_is_kept(self):
        self.assertEqual("user-1", self.record(user_id="user-1").user_id)

    def test_unreadable_user_does_not_break_logging(self):
        class Request:
            @property
            def user(self):
                raise RuntimeError("DB 연결 끊김")

        self.assertEqual("-", self.record(request=Request()).user_id)
        self.assertEqual("-", self.record().user_id)
