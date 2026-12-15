import unittest

from collectors import contest_rss, gongmoaview, repository

BASE = "https://www.gongmoaview.com"

FEED = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel><title>공모아뷰</title>
<item><title>해커톤 공모전</title><link>{BASE}/contests/1-a</link><guid isPermaLink="true">{BASE}/contests/1-a</guid>
<category>공모전</category><description>주최 테스트기관 · 접수 2026.12.15 ~ 2027.01.15 · 상금 기타</description>
<pubDate>Tue, 15 Dec 2026 14:40:00 +0900</pubDate></item>
<item><title>심사 배점 비교</title><link>{BASE}/board/insight/99</link><guid>{BASE}/board/insight/99</guid>
<category>공모 인사이트</category><description>글</description><pubDate>Tue, 15 Dec 2026 15:19:13 +0900</pubDate></item>
<item><title>AI 부트캠프</title><link>{BASE}/contests/2-b</link><guid>{BASE}/contests/2-b</guid>
<category>교육·강연</category><description>주최 (주) 솔데스크 · 접수 2026.12.13 ~ 2026.12.20</description>
<pubDate>Sun, 13 Dec 2026 10:00:00 +0900</pubDate></item>
<item><title>guid 없는 공고</title><link>{BASE}/contests/3-c</link><category>공모전</category></item>
</channel></rss>""".encode()


class FakeCursor:
    def __init__(self, conn):
        self.conn = conn

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def execute(self, sql, params=None):
        self.conn.executed.append((sql, params))
        if "contest_raw_items" in sql and self.conn.fail_guids:
            if params[1] in self.conn.fail_guids:
                raise RuntimeError("db error")

    def fetchone(self):
        return ("run-1",)


class FakeConn:
    def __init__(self, fail_guids=()):
        self.executed = []
        self.fail_guids = set(fail_guids)
        self.rollbacks = 0

    def cursor(self):
        return FakeCursor(self)

    def commit(self):
        pass

    def rollback(self):
        self.rollbacks += 1

    def saved_keys(self):
        return [p[1] for s, p in self.executed if "INSERT INTO contest_raw_items" in s]

    def final_run(self):
        updates = [p for s, p in self.executed if s.startswith("UPDATE collection_runs")]
        return updates[-1]


class ParseTest(unittest.TestCase):
    def test_parse_feed_reads_all_fields(self):
        entries = gongmoaview.parse_feed(FEED)
        self.assertEqual(len(entries), 4)
        first = entries[0]
        self.assertEqual(first["guid"], f"{BASE}/contests/1-a")
        self.assertEqual(first["category"], "공모전")
        self.assertEqual(first["pub_date"], "Tue, 15 Dec 2026 14:40:00 +0900")
        self.assertIsNone(entries[3]["guid"])

    def test_contest_entry_detection(self):
        entries = gongmoaview.parse_feed(FEED)
        self.assertTrue(gongmoaview.is_contest_entry(entries[0]))
        self.assertFalse(gongmoaview.is_contest_entry(entries[1]))
        self.assertIsNone(gongmoaview.is_contest_entry({"link": None}))


class CollectTest(unittest.TestCase):
    def test_saves_only_contests_and_counts_failures(self):
        conn = FakeConn()
        result = contest_rss.collect(conn, fetch=lambda: FEED)
        self.assertEqual(conn.saved_keys(), [f"{BASE}/contests/1-a", f"{BASE}/contests/2-b"])
        self.assertEqual((result["fetched"], result["saved"], result["failed"]), (4, 2, 1))
        status, fetched, saved, failed, message, _ = conn.final_run()
        self.assertEqual((status, fetched, saved, failed), (repository.SUCCEEDED, 4, 2, 1))
        self.assertIsNotNone(message)

    def test_item_failure_does_not_stop_run(self):
        conn = FakeConn(fail_guids={f"{BASE}/contests/1-a"})
        result = contest_rss.collect(conn, fetch=lambda: FEED)
        self.assertEqual((result["saved"], result["failed"]), (1, 2))
        self.assertEqual(conn.rollbacks, 1)

    def test_fetch_failure_marks_run_failed(self):
        conn = FakeConn()

        def broken():
            raise OSError("timeout")

        with self.assertRaises(OSError):
            contest_rss.collect(conn, fetch=broken)
        status, fetched, saved, failed, message, _ = conn.final_run()
        self.assertEqual((status, fetched, saved, failed), (repository.FAILED, 0, 0, 0))
        self.assertNotIn("timeout", message)

    def test_broken_xml_marks_run_failed(self):
        conn = FakeConn()
        with self.assertRaises(Exception):
            contest_rss.collect(conn, fetch=lambda: b"<rss><channel>")
        self.assertEqual(conn.final_run()[0], repository.FAILED)

    def test_feed_without_contests_fails(self):
        feed = FEED.replace(b"/contests/", b"/board/")
        conn = FakeConn()
        with self.assertRaises(contest_rss.CollectionFailed):
            contest_rss.collect(conn, fetch=lambda: feed)
        self.assertEqual(conn.final_run()[0], repository.FAILED)


if __name__ == "__main__":
    unittest.main()
