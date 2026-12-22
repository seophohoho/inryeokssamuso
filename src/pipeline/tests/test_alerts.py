import json
import re
import tempfile
import unittest
import urllib.error
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from alerts import error_log, jobs, telegram

ENV = {"TELEGRAM_BOT_TOKEN": "123:secret", "TELEGRAM_CHAT_ID": "42"}


class TelegramTest(unittest.TestCase):
    @mock.patch.dict("os.environ", ENV)
    @mock.patch("alerts.telegram.urllib.request.urlopen")
    def test_sends_the_text_to_the_chat(self, urlopen):
        self.assertTrue(telegram.send("안녕"))

        request = urlopen.call_args.args[0]
        self.assertEqual("https://api.telegram.org/bot123:secret/sendMessage", request.full_url)
        self.assertEqual({"chat_id": "42", "text": "안녕"}, json.loads(request.data))

    @mock.patch("alerts.telegram.urllib.request.urlopen")
    def test_does_nothing_without_settings(self, urlopen):
        for missing in ENV:
            with self.subTest(missing), mock.patch.dict("os.environ", {**ENV, missing: ""}):
                self.assertFalse(telegram.send("안녕"))

        urlopen.assert_not_called()

    @mock.patch.dict("os.environ", ENV)
    @mock.patch("alerts.telegram.time.sleep")
    def test_a_temporary_failure_is_retried(self, sleep):
        busy = urllib.error.HTTPError("url", 429, "slow down", {}, None)
        with (
            mock.patch("alerts.telegram.urllib.request.urlopen", side_effect=[TimeoutError(), busy, mock.MagicMock()]) as urlopen,
            self.assertLogs("alerts.telegram", "WARNING"),
        ):
            self.assertTrue(telegram.send("안녕"))

        self.assertEqual(3, urlopen.call_count)
        self.assertEqual([0, 3, 10], [call.args[0] for call in sleep.call_args_list])

    @mock.patch.dict("os.environ", ENV)
    @mock.patch("alerts.telegram.time.sleep")
    def test_a_wrong_token_is_not_retried(self, sleep):
        denied = urllib.error.HTTPError("url", 401, "no", {}, None)
        with (
            mock.patch("alerts.telegram.urllib.request.urlopen", side_effect=denied) as urlopen,
            self.assertLogs("alerts.telegram", "WARNING"),
        ):
            self.assertFalse(telegram.send("안녕"))

        urlopen.assert_called_once()

    @mock.patch.dict("os.environ", ENV)
    @mock.patch("alerts.telegram.time.sleep", mock.Mock())
    def test_a_failed_send_is_logged_without_the_token(self):
        url = telegram.API_URL.format(ENV["TELEGRAM_BOT_TOKEN"])
        errors = [urllib.error.HTTPError(url, 401, "no", {}, None), TimeoutError(url), ValueError(url)]
        for error in errors:
            with (
                self.subTest(type(error).__name__),
                mock.patch("alerts.telegram.urllib.request.urlopen", side_effect=error),
                self.assertLogs("alerts.telegram", "WARNING") as logs,
            ):
                self.assertFalse(telegram.send("안녕"))
            self.assertNotIn("secret", "".join(logs.output))


class JobFailureTest(unittest.TestCase):
    def test_message_names_the_job_and_uses_seoul_time(self):
        text = jobs.failure_message("DB 백업", "database_backup", "backup", datetime(2026, 12, 22, 15, 5, tzinfo=UTC))

        self.assertIn("예약 작업 실패: DB 백업", text)
        self.assertIn("database_backup.backup", text)
        self.assertIn("12/23 00:05", text)

    @mock.patch("alerts.jobs.telegram.send")
    def test_every_failed_run_sends_one_message(self, send):
        alert = jobs.send_alert("DB 백업")
        context = {"dag": SimpleNamespace(dag_id="database_backup"), "ti": SimpleNamespace(task_id="backup")}

        alert(context)
        alert(context)

        self.assertEqual(2, send.call_count)
        self.assertIn("database_backup.backup", send.call_args.args[0])

    @mock.patch("alerts.jobs.telegram.send")
    def test_a_run_without_a_known_task_still_alerts(self, send):
        jobs.send_alert("DB 백업")({"dag": SimpleNamespace(dag_id="database_backup"), "reason": "timed_out"})

        self.assertIn("작업 database_backup\n", send.call_args.args[0])

    def test_several_slow_alerts_end_before_airflow_stops_them(self):
        longest = sum(telegram.WAITS_BEFORE_TRY) + telegram.TIMEOUT_SECONDS * len(telegram.WAITS_BEFORE_TRY)

        self.assertLess(longest * 4, 180)

    def test_every_scheduled_job_records_and_alerts_under_the_same_name(self):
        for file in sorted((Path(__file__).parents[1] / "dags").glob("*.py")):
            source = file.read_text()
            if "schedule=None" in source:
                continue
            with self.subTest(file.name):
                recorded = re.findall(r'"on_failure_callback": jobs\.record_error\("(.+)"\)', source)
                alerted = re.findall(r'    on_failure_callback=jobs\.send_alert\("(.+)"\)', source)
                self.assertEqual(1, len(recorded))
                self.assertEqual(recorded, alerted)


class ErrorLogTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def lines(self):
        return [json.loads(line) for file in self.folder.iterdir() for line in file.read_text().splitlines()]

    def test_a_failed_job_leaves_its_cause(self):
        try:
            raise ValueError("원인")
        except ValueError as error:
            context = {"ti": SimpleNamespace(dag_id="database_backup", task_id="backup"), "exception": error}

        with mock.patch.dict("os.environ", {"ERROR_LOG_DIR": str(self.folder)}):
            jobs.record_error("DB 백업")(context)

        (line,) = self.lines()
        self.assertEqual("PIPELINE", line["service"])
        self.assertEqual("예약 작업 실패: DB 백업 (database_backup.backup)", line["message"])
        self.assertEqual("ValueError: 원인", line["cause"])
        self.assertIn("test_alerts.py", line["detail"])

    def test_an_error_that_cannot_be_read_does_not_break_the_job(self):
        class Unprintable(Exception):
            def __str__(self):
                raise RuntimeError("읽을 수 없음")

        context = {"ti": SimpleNamespace(dag_id="contest_rss_collection", task_id="collect"), "exception": Unprintable()}
        with (
            mock.patch.dict("os.environ", {"ERROR_LOG_DIR": str(self.folder)}),
            self.assertLogs("alerts.error_log", "ERROR"),
        ):
            jobs.record_error("공모전 수집")(context)

    def test_broken_characters_do_not_lose_the_error(self):
        with mock.patch.dict("os.environ", {"ERROR_LOG_DIR": str(self.folder)}):
            error_log.write("실패", ValueError("깨진 제목 \ud83d"))

        self.assertEqual("ValueError: 깨진 제목 ?", self.lines()[0]["cause"])

    def test_a_job_killed_without_an_exception_is_still_recorded(self):
        with mock.patch.dict("os.environ", {"ERROR_LOG_DIR": str(self.folder)}):
            error_log.write("실패", None)

        (line,) = self.lines()
        self.assertEqual((None, None), (line["cause"], line["detail"]))

    def test_an_unwritable_folder_does_not_break_the_job(self):
        context = {"ti": SimpleNamespace(dag_id="database_backup", task_id="backup")}
        with (
            mock.patch.dict("os.environ", {"ERROR_LOG_DIR": str(self.folder / "missing")}),
            self.assertLogs("alerts.error_log", "ERROR"),
        ):
            jobs.record_error("DB 백업")(context)
