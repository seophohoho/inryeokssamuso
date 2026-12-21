import unittest
from datetime import date

from processors import contest_parser, contests

BASE = "https://www.gongmoaview.com"


def payload(title, description, link=None, category="공모전"):
    return {
        "guid": link or f"{BASE}/contests/{title}",
        "title": title,
        "link": link or f"{BASE}/contests/{title}",
        "category": category,
        "description": description,
        "pub_date": "Tue, 15 Dec 2026 14:40:00 +0900",
    }


class ParserTest(unittest.TestCase):
    def test_parses_organizer_and_dates(self):
        result = contest_parser.parse_description(
            "주최 한국환경공단 / 옥수수콘 · 접수 2026.12.15 ~ 2027.01.03 · 상금 다양한 혜택"
        )
        self.assertEqual(result["organizer"], "한국환경공단 / 옥수수콘")
        self.assertEqual(result["apply_starts_on"], date(2026, 12, 15))
        self.assertEqual(result["apply_ends_on"], date(2027, 1, 3))

    def test_description_without_prize(self):
        result = contest_parser.parse_description("주최 (주) 솔데스크 · 접수 2026.12.13 ~ 2026.12.20")
        self.assertEqual(result["organizer"], "(주) 솔데스크")
        self.assertEqual(result["apply_ends_on"], date(2026, 12, 20))

    def test_missing_or_broken_parts_become_none(self):
        self.assertEqual(
            contest_parser.parse_description(None),
            {"organizer": None, "apply_starts_on": None, "apply_ends_on": None},
        )
        result = contest_parser.parse_description("주최 기관 · 접수 2026.13.40 ~ 2026.12.20")
        self.assertIsNone(result["apply_starts_on"])
        self.assertEqual(result["apply_ends_on"], date(2026, 12, 20))
        self.assertEqual(result["organizer"], "기관")

    def test_published_at(self):
        parsed = contest_parser.parse_published_at("Tue, 15 Dec 2026 14:40:00 +0900")
        self.assertEqual(parsed.isoformat(), "2026-12-15T14:40:00+09:00")
        self.assertIsNone(contest_parser.parse_published_at("잘못된 값"))
        self.assertIsNone(contest_parser.parse_published_at(None))

    def assert_same(self, first, second, organizer="주최기관"):
        day = date(2026, 12, 27)
        self.assertEqual(
            contest_parser.dedup_key(first, organizer, date(2026, 12, 1), day),
            contest_parser.dedup_key(second, organizer, date(2026, 12, 14), day),
        )

    def assert_different(self, first, second, organizer="주최기관"):
        start, end = date(2026, 12, 1), date(2026, 12, 27)
        self.assertNotEqual(
            contest_parser.dedup_key(first, organizer, start, end),
            contest_parser.dedup_key(second, organizer, start, end),
        )

    def test_dedup_key_ignores_trailing_decorations(self):
        self.assert_same("팀 화이트 32기 모집", "팀 화이트 32기 모집 (~12/27)")
        self.assert_same("홍보영상 공모전", "홍보영상 공모전 (총상금 50만 원)")

    def test_dedup_key_ignores_prize_and_organizer_tags(self):
        self.assert_same("개발 공모전 2027", "[총상금 1,000만 원] 개발 공모전 2027")
        self.assert_same("웹소설 이벤트", "[환경재단] 웹소설 이벤트", "(재) 환경재단")

    def test_dedup_key_keeps_meaningful_notes(self):
        self.assert_different("장학생 모집 (대학생 부문)", "장학생 모집 (일반 부문)")
        self.assert_different("[국비지원] 물류 과정", "물류 과정")
        self.assert_different("창작대전 (영상 공모전)", "창작대전 (사진 공모전)")

    def test_dedup_key_separates_organizers_and_deadlines(self):
        day = date(2026, 12, 1)
        key = contest_parser.dedup_key("같은 제목", "가 기관", day, date(2026, 12, 10))
        self.assertNotEqual(key, contest_parser.dedup_key("같은 제목", "나 기관", day, date(2026, 12, 10)))
        self.assertNotEqual(key, contest_parser.dedup_key("같은 제목", "가 기관", day, date(2026, 12, 11)))

    def test_dedup_key_without_organizer_also_compares_start(self):
        end = date(2026, 12, 27)
        self.assertNotEqual(
            contest_parser.dedup_key("같은 제목", None, date(2026, 12, 1), end),
            contest_parser.dedup_key("같은 제목", None, date(2026, 12, 2), end),
        )


class FakeRepo:
    def __init__(self, items):
        self.items = items
        self.inserted = []
        self.updated = []
        self.alive = []
        self.deleted = []

    def load_alive_contests(self, conn):
        return self.alive

    def delete_contest(self, conn, contest_id):
        self.deleted.append(contest_id)

    def load_items(self, conn):
        return self.items

    def insert_contest(self, conn, raw_item_id, fields, duplicate):
        self.inserted.append((raw_item_id, fields, duplicate))

    def update_contest(self, conn, contest_id, fields):
        self.updated.append((contest_id, fields))


class FakeConn:
    def rollback(self):
        pass


def raw(raw_id, data, contest=None):
    item = {
        "raw_item_id": raw_id,
        "payload": data,
        "contest_id": None,
        "source_title": None,
        "source_description": None,
        "apply_starts_on": None,
        "apply_ends_on": None,
        "deleted_at": None,
        "organizer": None,
    }
    if contest:
        item.update(contest)
    return item


DESC = "주최 한국소비자포럼 · 접수 2026.12.14 ~ 2026.12.27"


class ProcessTest(unittest.TestCase):
    def test_creates_contest_with_parsed_fields(self):
        repo = FakeRepo([raw("r1", payload("공모전 A", DESC))])
        result = contests.process(FakeConn(), repo=repo)
        self.assertEqual(result, {"created": 1, "updated": 0, "duplicated": 0, "failed": 0})
        _, fields, duplicate = repo.inserted[0]
        self.assertFalse(duplicate)
        self.assertEqual(fields["organizer"], "한국소비자포럼")
        self.assertEqual(fields["apply_ends_on"], date(2026, 12, 27))
        self.assertEqual(fields["source_category"], "공모전")

    def test_later_duplicate_is_inserted_as_deleted(self):
        repo = FakeRepo([
            raw("r1", payload("팀 화이트 32기 모집", DESC, f"{BASE}/contests/1")),
            raw("r2", payload("팀 화이트 32기 모집 (~12/27)", DESC, f"{BASE}/contests/2")),
        ])
        result = contests.process(FakeConn(), repo=repo)
        self.assertEqual((result["created"], result["duplicated"]), (1, 1))
        self.assertEqual([d for _, _, d in repo.inserted], [False, True])

    def test_duplicate_of_existing_alive_contest(self):
        existing = raw(
            "r1",
            payload("팀 화이트 32기 모집", DESC, f"{BASE}/contests/1"),
            {
                "contest_id": "c1",
                "source_title": "팀 화이트 32기 모집",
                "source_description": DESC,
                "apply_starts_on": date(2026, 12, 14),
                "apply_ends_on": date(2026, 12, 27),
                "organizer": "한국소비자포럼",
            },
        )
        new = raw("r2", payload("팀 화이트 32기 모집 (~12/27)", DESC, f"{BASE}/contests/2"))
        repo = FakeRepo([existing, new])
        result = contests.process(FakeConn(), repo=repo)
        self.assertEqual((result["created"], result["updated"], result["duplicated"]), (0, 0, 1))
        self.assertTrue(repo.inserted[0][2])

    def test_removes_existing_duplicates_but_keeps_referenced_ones(self):
        repo = FakeRepo([])
        row = {
            "organizer": "한국소비자포럼",
            "apply_starts_on": date(2026, 12, 14),
            "apply_ends_on": date(2026, 12, 27),
            "referenced": False,
        }
        repo.alive = [
            {**row, "id": "c1", "source_title": "공모전 A", "referenced": True},
            {**row, "id": "c2", "source_title": "[총상금 10만 원] 공모전 A"},
            {**row, "id": "c3", "source_title": "공모전 A", "referenced": True},
            {**row, "id": "c4", "source_title": "공모전 B"},
        ]
        result = contests.process(FakeConn(), repo=repo)
        self.assertEqual(repo.deleted, ["c2"])
        self.assertEqual(result["duplicated"], 1)

    def test_unchanged_contest_is_left_alone(self):
        data = payload("공모전 A", DESC)
        item = raw("r1", data, {"contest_id": "c1", "source_title": "공모전 A", "source_description": DESC})
        repo = FakeRepo([item])
        result = contests.process(FakeConn(), repo=repo)
        self.assertEqual(result, {"created": 0, "updated": 0, "duplicated": 0, "failed": 0})
        self.assertEqual(repo.updated, [])

    def test_changed_source_updates_contest(self):
        data = payload("공모전 A", "주최 새기관 · 접수 2026.12.14 ~ 2026.12.31")
        item = raw("r1", data, {"contest_id": "c1", "source_title": "공모전 A", "source_description": DESC})
        repo = FakeRepo([item])
        result = contests.process(FakeConn(), repo=repo)
        self.assertEqual(result["updated"], 1)
        self.assertEqual(repo.updated[0][1]["organizer"], "새기관")

    def test_broken_item_is_counted_and_others_continue(self):
        broken = payload("제목", DESC)
        broken["link"] = None
        repo = FakeRepo([raw("r1", broken), raw("r2", payload("정상", DESC))])
        result = contests.process(FakeConn(), repo=repo)
        self.assertEqual((result["created"], result["failed"]), (1, 1))


if __name__ == "__main__":
    unittest.main()
