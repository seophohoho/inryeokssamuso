import json
import logging
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from django.test import SimpleTestCase, override_settings
from django.urls import path
from rest_framework.authentication import BaseAuthentication
from rest_framework.views import APIView

from common.exceptions import ApiError
from common.logs import ErrorFileHandler

USER_ID = "3f1c2a9e-5b7d-4c1a-9e2f-6a8b0c4d1e2f"


class SignedIn(BaseAuthentication):
    def authenticate(self, request):
        return SimpleNamespace(pk=USER_ID, is_authenticated=True), None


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


class ErrorFolder(SimpleTestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        settings = override_settings(ERROR_LOG_DIR=folder.name)
        settings.enable()
        self.addCleanup(settings.disable)

    def lines(self):
        return [json.loads(line) for file in self.folder.iterdir() for line in file.read_text().splitlines()]


@override_settings(ROOT_URLCONF=__name__)
class ErrorLogTest(ErrorFolder):
    def setUp(self):
        super().setUp()
        self.client.raise_request_exception = False

    def test_unhandled_error_records_the_cause_the_path_and_the_user(self):
        with self.assertLogs("django.request", "ERROR") as console:
            self.assertEqual(500, self.client.get("/broken?keyword=비밀").status_code)
        ErrorFileHandler().emit(console.records[0])

        (line,) = self.lines()
        self.assertEqual("API", line["service"])
        self.assertEqual(USER_ID, line["user_id"])
        self.assertEqual("Internal Server Error: /broken", line["message"])
        self.assertEqual("RuntimeError: 원인", line["cause"])
        self.assertTrue(line["detail"].startswith("Traceback"))
        self.assertNotIn("비밀", json.dumps(line, ensure_ascii=False))

    def test_configured_loggers_write_to_the_file(self):
        self.client.get("/anonymous")
        logging.getLogger("agent.runner").error("agent reply failed", extra={"user_id": USER_ID})

        first, second = self.lines()
        self.assertEqual(("Internal Server Error: /anonymous", None), (first["message"], first["user_id"]))
        self.assertEqual(("agent reply failed", USER_ID), (second["message"], second["user_id"]))
        self.assertEqual((None, None), (second["cause"], second["detail"]))

    def test_handled_server_error_records_the_original_cause_once(self):
        self.assertEqual(503, self.client.get("/unavailable").status_code)

        (line,) = self.lines()
        self.assertEqual(("Service Unavailable: /unavailable", USER_ID), (line["message"], line["user_id"]))
        self.assertEqual("ConnectionRefusedError: 연결 거부", line["cause"])
        self.assertIn("ApiError", line["detail"])

    def test_wrong_address_unknown_host_and_warnings_are_not_recorded(self):
        self.assertEqual(404, self.client.get("/nowhere").status_code)
        self.assertEqual(400, self.client.get("/broken", headers={"host": "bot.example"}).status_code)
        logging.getLogger("github_data.services").warning("다음에 다시 시도")

        self.assertEqual([], self.lines())


class ErrorFileHandlerTest(ErrorFolder):
    def test_file_is_named_by_day_and_appended(self):
        for created in (1766361600, 1766361601, 1766448000):
            record = logging.makeLogRecord({"msg": "실패"})
            record.created = created
            ErrorFileHandler().emit(record)

        self.assertEqual(["api-2025-12-22.jsonl", "api-2025-12-23.jsonl"], sorted(f.name for f in self.folder.iterdir()))
        self.assertEqual(3, len(self.lines()))

    def test_unreadable_user_does_not_lose_the_error(self):
        class Request:
            @property
            def user(self):
                raise RuntimeError("DB 연결 끊김")

        ErrorFileHandler().emit(logging.makeLogRecord({"msg": "실패", "request": Request()}))

        self.assertIsNone(self.lines()[0]["user_id"])

    def test_missing_folder_does_not_break_the_request(self):
        with override_settings(ERROR_LOG_DIR=str(self.folder / "missing")), mock.patch("sys.stderr") as stderr:
            ErrorFileHandler().emit(logging.makeLogRecord({"msg": "실패"}))

        self.assertTrue(stderr.write.called)

    def test_nothing_is_written_without_a_folder(self):
        with override_settings(ERROR_LOG_DIR=""), mock.patch("common.logs._append") as append:
            ErrorFileHandler().emit(logging.makeLogRecord({"msg": "실패"}))

        append.assert_not_called()
