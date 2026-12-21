import unittest

from collectors import contest_detail
from processors import enrichment

PAGE = """
<html><body><dl class="facts">
<dt>모집 유형</dt><dd>공모전</dd>
<dt>대상</dt><dd><span>대학생</span><span>대학원생</span></dd>
<dt>분야</dt><dd>기획/아이디어</dd>
<dt>접수 기간</dt><dd class="num">2026.12.13 ~ 2026.12.17</dd>
<dt>지역</dt><dd class="muted">별도 확인 필요 · 원래 공고에서 확인해 주세요</dd>
<dt>혜택·상금</dt><dd><small>상금(총상금 : 100만원)</small></dd>
<dt>활동 기간</dt><dd class="num">2026.12.01 ~ 2027.02.28</dd>
<dt>장소·방식</dt><dd>온라인</dd>
<dt>주최·주관</dt><dd><span>나무서원</span></dd>
</dl><dl class="other"><dt>대상</dt><dd>다른 곳</dd></dl></body></html>
"""


class ParseTest(unittest.TestCase):
    def test_reads_known_facts_only(self):
        facts = contest_detail.parse_facts(PAGE)
        self.assertEqual(facts["audience"], "대학생, 대학원생")
        self.assertEqual(facts["field"], "기획/아이디어")
        self.assertEqual(facts["prize"], "상금(총상금 : 100만원)")
        self.assertNotIn("region", facts)
        self.assertEqual(facts["activity"], "2026.12.01 ~ 2027.02.28")
        self.assertEqual(facts["mode"], "온라인")

    def test_unknown_values_are_dropped(self):
        page = '<dl class="facts"><dt>혜택·상금</dt><dd>원문에서 확인</dd><dt>대상</dt><dd>누구나</dd></dl>'
        self.assertEqual(contest_detail.parse_facts(page), {"audience": "누구나"})

    def test_audience_note_in_small_tag_is_dropped(self):
        page = '<dl class="facts"><dt>대상</dt><dd><span>누구나</span><small>팀 대표의 경우 확인 필</small></dd></dl>'
        self.assertEqual(contest_detail.parse_facts(page), {"audience": "누구나"})

    def test_page_without_facts(self):
        self.assertEqual(contest_detail.parse_facts("<html></html>"), {})

    def test_only_gongmoaview_contest_pages_are_allowed(self):
        self.assertTrue(contest_detail.is_allowed_url("https://www.gongmoaview.com/contests/1-a"))
        for url in ["http://www.gongmoaview.com/contests/1", "https://example.com/contests/1",
                    "https://www.gongmoaview.com/go/1", None]:
            self.assertFalse(contest_detail.is_allowed_url(url), url)
        with self.assertRaises(ValueError):
            contest_detail.fetch_page("https://example.com/contests/1")


class FakeRepo:
    def __init__(self, contests):
        self.contests = contests
        self.saved = []

    def load_without_detail(self, conn, limit):
        return self.contests[:limit]

    def save_detail(self, conn, contest_id, detail, summary):
        self.saved.append((contest_id, detail, summary))


class FakeConn:
    def rollback(self):
        pass


def contest(number, organizer="나무서원"):
    return {"id": number, "source_url": f"https://www.gongmoaview.com/contests/{number}", "source_title": "교육 데이터 해커톤", "organizer": organizer}


class EnrichTest(unittest.TestCase):
    def test_saves_audience_and_factual_summary(self):
        repo = FakeRepo([contest(1)])
        counts = enrichment.enrich(FakeConn(), repo=repo, fetch=lambda url: PAGE, sleep=lambda s: None)
        self.assertEqual(counts, {"enriched": 1, "empty": 0, "failed": 0})
        _, detail, summary = repo.saved[0]
        self.assertEqual(detail["eligibility"], ["대학생", "대학원생"])
        self.assertEqual(detail["field_raw"], "기획/아이디어")
        self.assertEqual(detail["field"], ["AI/데이터"])
        self.assertIsNone(detail["region"])
        self.assertEqual(detail["activity_period"], "2026.12.01 ~ 2027.02.28")
        self.assertEqual(detail["prize"], "상금(총상금 : 100만원)")
        self.assertIn("기획/아이디어 분야 공고입니다.", summary)
        self.assertIn("주최는 나무서원입니다.", summary)
        self.assertIn("총상금 : 100만원", summary)
        self.assertIn("활동 기간은 2026.12.01 ~ 2027.02.28입니다.", summary)
        self.assertNotIn("진행 방식", summary)

    def test_empty_page_saves_nothing_and_failure_does_not_stop_others(self):
        def fetch(url):
            if url.endswith("/1"):
                raise OSError("down")
            if url.endswith("/2"):
                return "<html></html>"
            return PAGE

        repo = FakeRepo([contest(1), contest(2, organizer=None), contest(3)])
        pauses = []
        counts = enrichment.enrich(FakeConn(), repo=repo, fetch=fetch, sleep=pauses.append)
        self.assertEqual(counts, {"enriched": 1, "empty": 1, "failed": 1})
        self.assertEqual([saved[0] for saved in repo.saved], [3])
        self.assertEqual(len(pauses), 2)

    def test_limit_is_respected(self):
        repo = FakeRepo([contest(n) for n in range(30)])
        counts = enrichment.enrich(FakeConn(), repo=repo, fetch=lambda url: PAGE, sleep=lambda s: None, limit=5)
        self.assertEqual(counts["enriched"], 5)


if __name__ == "__main__":
    unittest.main()
