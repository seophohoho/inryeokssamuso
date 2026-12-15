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

    def test_dedup_key_ignores_trailing_deadline_note(self):
        a = contest_parser.dedup_key("나를 브랜딩 하라! 팀 화이트 32기 모집", date(2026, 12, 14), date(2026, 12, 27))
        b = contest_parser.dedup_key("나를 브랜딩 하라! 팀 화이트 32기 모집 (~12/27)", date(2026, 12, 14), date(2026, 12, 27))
        self.assertEqual(a, b)

    def test_dedup_key_separates_different_dates(self):
        a = contest_parser.dedup_key("같은 제목", date(2026, 12, 1), date(2026, 12, 10))
        b = contest_parser.dedup_key("같은 제목", date(2026, 12, 1), date(2026, 12, 11))
        self.assertNotEqual(a, b)


class FakeRepo:
    def __init__(self, items):
        self.items = items
        self.inserted = []
        self.updated = []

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
            },
        )
        new = raw("r2", payload("팀 화이트 32기 모집 (~12/27)", DESC, f"{BASE}/contests/2"))
        repo = FakeRepo([existing, new])
        result = contests.process(FakeConn(), repo=repo)
        self.assertEqual((result["created"], result["updated"], result["duplicated"]), (0, 0, 1))
        self.assertTrue(repo.inserted[0][2])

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
