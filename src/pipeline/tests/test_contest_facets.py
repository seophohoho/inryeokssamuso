import unittest

from processors import contest_facets


class EligibilityTest(unittest.TestCase):
    def test_known_labels_are_kept_in_order_without_duplicates(self):
        raw = "중학생 · 고등학생, 청소년 / 대학생, 대학생"
        self.assertEqual(contest_facets.normalize_eligibility(raw), ["중학생", "고등학생", "청소년", "대학생"])

    def test_unknown_words_become_other_and_aliases_are_mapped(self):
        self.assertEqual(contest_facets.normalize_eligibility("제한 없음, 외국인"), ["누구나", "기타"])

    def test_empty_is_empty_list(self):
        self.assertEqual(contest_facets.normalize_eligibility(None), [])


class FieldTest(unittest.TestCase):
    def test_rules_use_raw_field_and_title(self):
        self.assertEqual(contest_facets.classify_field("게임/소프트웨어 · 영상/UCC", "개발 공모전"), ["게임"])
        self.assertEqual(contest_facets.classify_field("기획/아이디어", "AI 트레이딩 해커톤"), ["AI/데이터"])
        self.assertEqual(contest_facets.classify_field("웹/모바일", "앱 개발"), ["웹", "모바일"])

    def test_nothing_matched_is_other(self):
        self.assertEqual(contest_facets.classify_field("기획/아이디어", "아이디어 경진대회"), ["기타"])
        self.assertEqual(contest_facets.classify_field(None, None), ["기타"])

    def test_latin_words_inside_other_words_do_not_match(self):
        self.assertEqual(contest_facets.classify_field("training", "main contest"), ["기타"])


class RegionTest(unittest.TestCase):
    def test_nationwide_wins(self):
        self.assertEqual(contest_facets.normalize_region("전국·온라인"), "전국")

    def test_province_names_are_shortened(self):
        self.assertEqual(contest_facets.normalize_region("서울특별시 강남구"), "서울")
        self.assertEqual(contest_facets.normalize_region("충청남도 천안"), "충남")
        self.assertEqual(contest_facets.normalize_region("경상북도"), "경북")

    def test_online_only_or_empty_is_none(self):
        self.assertIsNone(contest_facets.normalize_region("온라인"))
        self.assertIsNone(contest_facets.normalize_region(None))


if __name__ == "__main__":
    unittest.main()
