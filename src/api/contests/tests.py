import uuid
from datetime import date, datetime, timedelta, timezone as dt_timezone

from django.utils import timezone
from rest_framework.test import APIClient, APITestCase

from contests.models import Contest, ContestRawItem, ContestTechnology
from technologies.models import Technology


class FakeUser:
    is_authenticated = True


class ContestApiTest(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.client.force_authenticate(user=FakeUser())
        self.today = timezone.localdate()
        self.python = Technology.objects.create(name="Python")
        self.vue = Technology.objects.create(name="Vue")
        self.hackathon = self.make(
            "교육 데이터 해커톤",
            kind="HACKATHON",
            dev=True,
            ends=self.today + timedelta(days=10),
            published=datetime(2026, 12, 14, tzinfo=dt_timezone.utc),
            technologies=[self.python],
        )
        self.contest = self.make(
            "백엔드 경진대회",
            kind="CONTEST",
            dev=True,
            ends=self.today + timedelta(days=3),
            published=datetime(2026, 12, 10, tzinfo=dt_timezone.utc),
            technologies=[self.python, self.vue],
            summary="Django 서비스를 만드는 대회",
        )
        self.ended = self.make(
            "지난 해커톤",
            kind="HACKATHON",
            dev=True,
            ends=self.today - timedelta(days=5),
            published=datetime(2026, 12, 1, tzinfo=dt_timezone.utc),
        )
        self.no_deadline = self.make(
            "마감일 없는 행사",
            kind="EVENT",
            dev=True,
            ends=None,
            published=None,
        )
        self.non_dev = self.make("성악 콩쿠르", kind="CONTEST", dev=False, ends=self.today + timedelta(days=1))
        self.unclassified = self.make("미분류 공고", kind=None, dev=None, ends=None)

    def make(self, title, kind, dev, ends, published=None, technologies=(), summary=None):
        raw = ContestRawItem.objects.create(
            provider="test",
            external_key=str(uuid.uuid4()),
            payload={},
            collected_at=timezone.now(),
        )
        contest = Contest.objects.create(
            raw_item=raw,
            source_title=title,
            source_url=f"https://example.com/{raw.external_key}",
            source_description=f"{title} 설명",
            source_published_at=published,
            kind=kind,
            is_dev_related=dev,
            summary=summary,
            apply_starts_on=date(2026, 12, 1),
            apply_ends_on=ends,
        )
        for technology in technologies:
            ContestTechnology.objects.create(contest=contest, technology=technology)
        return contest

    def titles(self, response):
        return [item["source_title"] for item in response.data["data"]["items"]]

    def test_list_defaults_to_dev_related_latest_first(self):
        response = self.client.get("/api/v1/contests")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            self.titles(response),
            ["교육 데이터 해커톤", "백엔드 경진대회", "지난 해커톤", "마감일 없는 행사"],
        )
        self.assertEqual(response.data["meta"], {"page": 1, "size": 20, "total": 4})
        self.assertIsNone(response.data["error"])

    def test_list_item_shape(self):
        response = self.client.get("/api/v1/contests", {"keyword": "백엔드"})
        item = response.data["data"]["items"][0]
        self.assertEqual(
            set(item),
            {
                "id", "source_title", "kind", "summary", "organizer", "apply_starts_on",
                "apply_ends_on", "technologies", "source_published_at",
            },
        )
        self.assertEqual([t["name"] for t in item["technologies"]], ["Python", "Vue"])
        self.assertEqual(item["summary"], "Django 서비스를 만드는 대회")
        self.assertIsNone(item["organizer"])

    def test_dev_only_false_includes_everything_classified_or_not(self):
        response = self.client.get("/api/v1/contests", {"dev_only": "false"})
        self.assertEqual(response.data["meta"]["total"], 6)

    def test_keyword_matches_title_summary_and_description(self):
        self.assertEqual(self.titles(self.client.get("/api/v1/contests", {"keyword": "Django"})), ["백엔드 경진대회"])
        self.assertEqual(self.titles(self.client.get("/api/v1/contests", {"keyword": "마감일 없는 행사 설명"})), ["마감일 없는 행사"])

    def test_kind_filter(self):
        response = self.client.get("/api/v1/contests", {"kind": "HACKATHON"})
        self.assertEqual(self.titles(response), ["교육 데이터 해커톤", "지난 해커톤"])

    def test_technology_filter_matches_any_without_duplicates(self):
        ids = f"{self.python.id},{self.vue.id}"
        response = self.client.get("/api/v1/contests", {"technology_ids": ids})
        self.assertEqual(self.titles(response), ["교육 데이터 해커톤", "백엔드 경진대회"])
        response = self.client.get("/api/v1/contests", {"technology_ids": str(self.vue.id)})
        self.assertEqual(self.titles(response), ["백엔드 경진대회"])

    def test_open_only_excludes_ended_and_without_deadline(self):
        response = self.client.get("/api/v1/contests", {"open_only": "true"})
        self.assertEqual(self.titles(response), ["교육 데이터 해커톤", "백엔드 경진대회"])

    def test_deadline_sort_puts_soonest_first_then_ended_then_unknown(self):
        response = self.client.get("/api/v1/contests", {"sort": "deadline"})
        self.assertEqual(
            self.titles(response),
            ["백엔드 경진대회", "교육 데이터 해커톤", "지난 해커톤", "마감일 없는 행사"],
        )

    def test_pagination(self):
        first = self.client.get("/api/v1/contests", {"size": 3, "page": 1})
        second = self.client.get("/api/v1/contests", {"size": 3, "page": 2})
        self.assertEqual(len(first.data["data"]["items"]), 3)
        self.assertEqual(len(second.data["data"]["items"]), 1)
        self.assertEqual(first.data["meta"], {"page": 1, "size": 3, "total": 4})
        empty = self.client.get("/api/v1/contests", {"size": 3, "page": 9})
        self.assertEqual(empty.status_code, 200)
        self.assertEqual(empty.data["data"]["items"], [])

    def test_deleted_contests_are_hidden(self):
        self.hackathon.delete()
        response = self.client.get("/api/v1/contests")
        self.assertNotIn("교육 데이터 해커톤", self.titles(response))
        detail = self.client.get(f"/api/v1/contests/{self.hackathon.id}")
        self.assertEqual(detail.status_code, 404)

    def test_invalid_queries_return_validation_error(self):
        for params in [
            {"kind": "WRONG"},
            {"sort": "popular"},
            {"page": 0},
            {"size": 101},
            {"technology_ids": "not-a-uuid"},
            {"dev_only": "maybe"},
        ]:
            response = self.client.get("/api/v1/contests", params)
            self.assertEqual(response.status_code, 400, params)
            self.assertEqual(response.data["error"]["code"], "VALIDATION_ERROR")
            self.assertEqual(len(response.data["error"]["fields"]), 1, params)

    def test_detail(self):
        response = self.client.get(f"/api/v1/contests/{self.contest.id}")
        self.assertEqual(response.status_code, 200)
        data = response.data["data"]
        self.assertEqual(data["id"], str(self.contest.id))
        self.assertEqual(data["kind"], "CONTEST")
        self.assertIs(data["is_dev_related"], True)
        self.assertEqual(data["source_url"], self.contest.source_url)
        self.assertIsNone(data["eligibility"])
        self.assertEqual([t["name"] for t in data["technologies"]], ["Python", "Vue"])

    def test_detail_shows_unclassified_contest(self):
        response = self.client.get(f"/api/v1/contests/{self.unclassified.id}")
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.data["data"]["kind"])
        self.assertIsNone(response.data["data"]["is_dev_related"])

    def test_detail_not_found(self):
        response = self.client.get(f"/api/v1/contests/{uuid.uuid4()}")
        self.assertEqual(response.status_code, 404)
        self.assertEqual(
            response.data["error"], {"code": "NOT_FOUND", "message": "공모전이 없습니다."}
        )

    def test_login_is_required(self):
        anonymous = APIClient()
        response = anonymous.get("/api/v1/contests")
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.data["error"]["code"], "AUTH_REQUIRED")
