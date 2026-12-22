import json
import tempfile
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest import mock

from collectors import activity_log

START = datetime(2026, 12, 22, 1, 0, tzinfo=UTC)


def make_event(name, seconds, kind="CONTEST_SEARCH", user="u1", keyword="AI", **fields):
    return {
        "id": name,
        "user_id": user,
        "kind": kind,
        "mode": "METAVERSE",
        "occurred_at": START + timedelta(seconds=seconds),
        "target_id": None,
        "keyword": keyword,
        "result_count": 0,
        **fields,
    }


def ids(events):
    return [event["id"] for event in events]


class WithoutRepeatsTest(unittest.TestCase):
    def test_keeps_only_the_first_search_within_thirty_seconds(self):
        events = [make_event("c", 31), make_event("a", 0, result_count=0), make_event("b", 30, result_count=3)]

        kept = activity_log.without_repeats(events, [])

        self.assertEqual(["a", "c"], ids(kept))
        self.assertEqual(0, kept[0]["result_count"])

    def test_window_starts_at_the_kept_search_and_does_not_slide(self):
        events = [make_event("a", 0), make_event("b", 20), make_event("c", 40)]

        self.assertEqual(["a", "c"], ids(activity_log.without_repeats(events, [])))

    def test_other_user_board_or_keyword_is_another_search(self):
        events = [
            make_event("a", 0),
            make_event("b", 1, user="u2"),
            make_event("c", 2, kind="POST_SEARCH"),
            make_event("d", 3, keyword="웹"),
        ]

        self.assertEqual(["a", "b", "c", "d"], ids(activity_log.without_repeats(events, [])))

    def test_views_are_never_dropped(self):
        events = [make_event(name, 0, kind="CONTEST_VIEW", keyword=None, target_id="t") for name in "ab"]

        self.assertEqual(["a", "b"], ids(activity_log.without_repeats(events, [])))

    def test_search_saved_by_the_previous_run_still_counts(self):
        stored = [make_event("a", 0)]

        self.assertEqual(["c"], ids(activity_log.without_repeats([make_event("b", 10), make_event("c", 40)], stored)))

    def test_running_again_keeps_the_same_searches(self):
        events = [make_event("a", 0), make_event("b", 10), make_event("c", 40), make_event("d", 50)]
        first = activity_log.without_repeats(events, [])

        self.assertEqual(["a", "c"], ids(first))
        self.assertEqual([], activity_log.without_repeats(events, first))


class LoadTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.conn = mock.MagicMock()
        self.conn.__exit__.return_value = False
        self.conn.cursor.return_value.__exit__.return_value = False

    def write(self, name, *lines):
        path = self.folder / name
        path.write_text("".join(f"{line}\n" for line in lines))
        return path

    def line(self, name, seconds=0):
        event = make_event(name, seconds)
        return json.dumps({**event, "occurred_at": event["occurred_at"].isoformat()})

    def load(self, now, **insert):
        with (
            mock.patch.object(activity_log.activity_repository, "load_events", return_value=[]),
            mock.patch.object(activity_log.activity_repository, "insert_events", **insert) as insert_events,
        ):
            result = activity_log.load(self.conn, self.folder, now)
        return result, insert_events

    def test_leaves_the_file_that_may_still_be_written(self):
        closed = self.write("20261222T0100.jsonl", self.line("a"))
        still_open = self.write("20261222T0101.jsonl", self.line("b", 60))

        result, insert_events = self.load(START + timedelta(minutes=2, seconds=59), return_value=1)

        self.assertEqual({"files": 1, "read": 1, "saved": 1, "broken": 0}, result)
        self.assertEqual(["a"], ids(insert_events.call_args.args[1]))
        self.assertFalse(closed.exists())
        self.assertTrue(still_open.exists())

    def test_keeps_the_file_when_saving_fails(self):
        path = self.write("20261222T0100.jsonl", self.line("a"))

        with self.assertRaises(RuntimeError):
            self.load(START + timedelta(hours=1), side_effect=RuntimeError)

        self.assertTrue(path.exists())

    def test_skips_a_half_written_line(self):
        self.write("20261222T0100.jsonl", self.line("a"), self.line("b", 1)[:40], self.line("c", 60))

        with self.assertLogs("collectors.activity_log", "WARNING"):
            result, insert_events = self.load(START + timedelta(hours=1), return_value=2)

        self.assertEqual(1, result["broken"])
        self.assertEqual(["a", "c"], ids(insert_events.call_args.args[1]))

    def test_keeps_the_file_when_the_format_is_unknown(self):
        path = self.write("20261222T0100.jsonl", json.dumps({"id": "a"}))

        with self.assertRaises(KeyError):
            self.load(START + timedelta(hours=1), return_value=0)

        self.assertTrue(path.exists())

    def test_does_nothing_without_files(self):
        result, insert_events = self.load(START)

        self.assertEqual({"files": 0, "read": 0, "saved": 0, "broken": 0}, result)
        insert_events.assert_not_called()

    def test_purge_deletes_files_that_could_not_be_loaded_for_seven_days(self):
        expired = self.write("20261222T0059.jsonl", json.dumps({"id": "a"}))
        kept = self.write("20261222T0100.jsonl", self.line("b"))

        with (
            mock.patch.object(activity_log.activity_repository, "delete_events_before", return_value=3) as delete_events,
            self.assertLogs("collectors.activity_log", "WARNING"),
        ):
            result = activity_log.purge(self.conn, self.folder, START + timedelta(days=7))

        self.assertEqual({"files": 1, "rows": 3}, result)
        self.assertEqual(START, delete_events.call_args.args[1])
        self.assertFalse(expired.exists())
        self.assertTrue(kept.exists())
