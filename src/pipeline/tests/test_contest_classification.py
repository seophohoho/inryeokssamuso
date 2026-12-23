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
            "AI 개발자 컨퍼런스 2027",
            "클라우드 보안 세미나 참가자 모집",
            "「AI Co-Scientist Challenge Korea 2027」 대회",
        ]:
            self.assertIsNone(contest_rules.classify_by_rules(contest(title)), title)

    def test_course_and_support_ads_are_not_dev_related(self):
        for title, category in [
            ("[수강료 전액 지원] LG CNS AI캠퍼스 MCP 기반 Agentic AI 서비스 개발자 과정", "교육·강연"),
            ("[전액무료] 피지컬 AI·온디바이스 AI 부트캠프 12월개강 (서울/대전/울산)", "교육·강연"),
            ("[채용 연계] 경남 우주항공 방산 실무인재 양성 부트캠프 글로컬테크아카데미 2기", "대외활동"),
            ("[프로그래머스] AI Campus 런칭 기념! 1월 개강 과정 사전 알림 이벤트", "공모전"),
            ("면접왕이형과 함께하는 반도체 X AI 8일 단기 집중과정 참여자 모집", "교육·강연"),
            ("자소설닷컴: AI 마케팅 자동화 취업캠프", "교육·강연"),
            ("전주대 AI융합비즈니스학과에서 전북 도민을 위한 AI 무료 특강", "교육·강연"),
            ("[국비지원]AI 스마트무역 해양·물류관리 실무자 양성", "교육·강연"),
            ("골든래빗 빠르게 따는 정보보안기사 실기 베타리더 20명 한정 모집", "대외활동"),
            ("2026 JST공유대학(원) 드림업 기업분석 & 창업아이디어 경진대회", "공모전"),
        ]:
            result = contest_rules.classify_by_rules(contest(title, category))
            self.assertIsNotNone(result, title)
            self.assertFalse(result["is_dev_related"], title)

    def test_participation_events_stay_candidates_even_if_description_mentions_course(self):
        self.assertIsNone(
            contest_rules.classify_by_rules(contest("ax해커톤 1기", description="교육과정 수료자 우대, 멘토링 제공"))
        )
        self.assertIsNone(contest_rules.classify_by_rules(contest("AI 개발 챌린지", description="수강생 대상")))

    def test_business_contest_with_build_requirement_stays_candidate(self):
        self.assertIsNone(contest_rules.classify_by_rules(contest("창업 아이디어 앱 개발 해커톤")))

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

    def test_prompt_counts_software_building_contests_as_dev_related(self):
        messages = llm.build_messages([contest("제3회 컴투스 글로벌 게임개발 공모전")], [])
        self.assertIn("게임·앱·웹·소프트웨어를 직접 개발해 출품하는 공모전", messages[0]["content"])

    def test_call_chat_requires_key(self):
        import os

        saved = os.environ.pop("ANTHROPIC_API_KEY", None)
        try:
            with self.assertRaises(llm.LlmNotConfigured):
                llm.call_chat([])
        finally:
            if saved is not None:
                os.environ["ANTHROPIC_API_KEY"] = saved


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
