import json
import unittest

from processors import classification, contest_rules, llm


def contest(title, category="공모전", description=""):
    return {
        "id": title,
        "source_title": title,
        "source_category": category,
        "source_description": description,
    }


class RulesTest(unittest.TestCase):
    def test_non_dev_titles_are_decided_by_rules(self):
        for title, category in [
            ("2027 제1회 대한민국 국제 성악 콩쿠르", "공모전"),
            ("제 16기 한국환경공단 대학생 기자단 푸루미(美) 모집", "대외활동"),
            ("1365 파주 운정역 유기견 보호소 봉사자 모집", "대외활동"),
            ("2027 관악아트홀 전시실 기획대관사업 공모", "공모전"),
        ]:
            result = contest_rules.classify_by_rules(contest(title, category))
            self.assertIsNotNone(result, title)
            self.assertFalse(result["is_dev_related"])

    def test_dev_looking_titles_go_to_llm(self):
        for title in [
            "ax해커톤 1기",
            "[왕건카레] 전국 AI 숏폼 공모전",
            "LG CNS AI캠퍼스 MCP 기반 Agentic AI 서비스 개발자 과정",
            "골든래빗 빠르게 따는 정보보안기사 실기 베타리더 20명 한정 모집",
            "「AI Co-Scientist Challenge Korea 2027」 대회",
        ]:
            self.assertIsNone(contest_rules.classify_by_rules(contest(title)), title)

    def test_kind_by_category(self):
        self.assertEqual(contest_rules.classify_by_rules(contest("음악 대회", "공모전"))["kind"], "CONTEST")
        self.assertEqual(contest_rules.classify_by_rules(contest("글쓰기 강연", "교육·강연"))["kind"], "EVENT")
        self.assertEqual(contest_rules.classify_by_rules(contest("서포터즈 모집", "대외활동"))["kind"], "OTHER")
        self.assertEqual(contest_rules.classify_by_rules(contest("서포터즈 모집", "기타"))["kind"], "OTHER")

    def test_latin_words_need_boundaries(self):
        self.assertIsNone(contest_rules.classify_by_rules(contest("AI 영상 공모")))
        self.assertIsNotNone(contest_rules.classify_by_rules(contest("Mail 디자인 공모전")))


class ParseTest(unittest.TestCase):
    def test_parse_valid_items_and_filter_technologies(self):
        content = json.dumps(
            {
                "items": [
                    {"id": 1, "kind": "HACKATHON", "is_dev_related": True, "technologies": ["python", "Unknown", "Python"]},
                    {"id": 2, "kind": "CONTEST", "is_dev_related": False, "technologies": []},
                ]
            }
        )
        result = llm.parse_response(content, 2, ["Python", "Vue"])
        self.assertEqual(result[0], {"kind": "HACKATHON", "is_dev_related": True, "technologies": ["Python"]})
        self.assertEqual(result[1]["is_dev_related"], False)

    def test_invalid_items_are_dropped(self):
        content = json.dumps(
            {
                "items": [
                    {"id": 1, "kind": "WRONG", "is_dev_related": True, "technologies": []},
                    {"id": 2, "kind": "EVENT", "is_dev_related": "yes", "technologies": []},
                    {"id": 9, "kind": "EVENT", "is_dev_related": True, "technologies": []},
                    {"id": "3", "kind": "EVENT", "is_dev_related": True, "technologies": []},
                    {"id": 3, "kind": "EVENT", "is_dev_related": True, "technologies": "Python"},
                ]
            }
        )
        result = llm.parse_response(content, 3, ["Python"])
        self.assertEqual(list(result), [2])
        self.assertEqual(result[2]["technologies"], [])

    def test_prompt_lists_contests_and_allowed_technologies(self):
        messages = llm.build_messages([contest("ax해커톤 1기", "공모전", "주최 기관")], ["Python"])
        self.assertIn("1. 제목: ax해커톤 1기", messages[1]["content"])
        self.assertIn("허용 기술 목록: Python", messages[1]["content"])

    def test_call_chat_requires_key(self):
        import os

        saved = os.environ.pop("LLM_API_KEY", None)
        try:
            with self.assertRaises(llm.LlmNotConfigured):
                llm.call_chat([])
        finally:
            if saved is not None:
                os.environ["LLM_API_KEY"] = saved


class FakeRepo:
    def __init__(self, contests, technologies=None, aliases=None):
        self.contests = contests
        self.technologies = technologies or {}
        self.aliases = aliases or {}
        self.saved = []

    def load_unclassified(self, conn):
        return self.contests

    def load_technologies(self, conn):
        return self.technologies, self.aliases

    def save_classification(self, conn, contest_id, result, technology_ids):
        self.saved.append((contest_id, result, technology_ids))


class FakeConn:
    def rollback(self):
        pass


class ClassifyTest(unittest.TestCase):
    def setUp(self):
        self.contests = [
            contest("성악 콩쿠르"),
            contest("ax해커톤 1기"),
            contest("AI 영화 공모전"),
        ]

    def test_rules_and_llm_split(self):
        repo = FakeRepo(self.contests, {"Python": "t1"}, {"파이썬": "Python"})

        def fake_batch(batch, names):
            self.assertEqual(names, ["Python"])
            return {
                0: {"kind": "HACKATHON", "is_dev_related": True, "technologies": ["Python"]},
                1: {"kind": "CONTEST", "is_dev_related": False, "technologies": []},
            }

        counts = classification.classify(FakeConn(), repo=repo, classify_batch=fake_batch, llm_ready=lambda: True)
        self.assertEqual(counts, {"by_rules": 1, "by_llm": 2, "failed": 0, "skipped": 0})
        saved = {cid: (r, ids) for cid, r, ids in repo.saved}
        self.assertEqual(saved["ax해커톤 1기"][1], ["t1"])
        self.assertFalse(saved["성악 콩쿠르"][0]["is_dev_related"])

    def test_without_llm_key_rules_still_saved_and_rest_skipped(self):
        repo = FakeRepo(self.contests)
        counts = classification.classify(FakeConn(), repo=repo, llm_ready=lambda: False)
        self.assertEqual(counts, {"by_rules": 1, "by_llm": 0, "failed": 0, "skipped": 2})
        self.assertEqual(len(repo.saved), 1)

    def test_llm_failure_leaves_contests_unclassified(self):
        repo = FakeRepo(self.contests)

        def broken(batch, names):
            raise OSError("timeout")

        counts = classification.classify(FakeConn(), repo=repo, classify_batch=broken, llm_ready=lambda: True)
        self.assertEqual((counts["by_rules"], counts["by_llm"], counts["failed"]), (1, 0, 2))
        self.assertEqual(len(repo.saved), 1)

    def test_missing_item_in_response_counts_as_failed(self):
        repo = FakeRepo(self.contests)
        counts = classification.classify(
            FakeConn(),
            repo=repo,
            classify_batch=lambda b, n: {0: {"kind": "EVENT", "is_dev_related": True, "technologies": []}},
            llm_ready=lambda: True,
        )
        self.assertEqual((counts["by_llm"], counts["failed"]), (1, 1))

    def test_batches_of_twenty(self):
        many = [contest(f"AI 공모 {i}") for i in range(45)]
        sizes = []

        def fake(batch, names):
            sizes.append(len(batch))
            return {i: {"kind": "CONTEST", "is_dev_related": False, "technologies": []} for i in range(len(batch))}

        classification.classify(FakeConn(), repo=FakeRepo(many), classify_batch=fake, llm_ready=lambda: True)
        self.assertEqual(sizes, [20, 20, 5])


if __name__ == "__main__":
    unittest.main()
