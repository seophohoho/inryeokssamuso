import uuid
import urllib.error
from datetime import date, timedelta
from unittest import mock

from django.test import SimpleTestCase
from django.utils import timezone
from rest_framework.test import APIClient, APITestCase

from contests import search
from contests.models import Contest, ContestRawItem, ContestTechnology
from technologies.models import Technology


class FakeUser:
    is_authenticated = True


def authenticated_client():
    client = APIClient()
    client.force_authenticate(user=FakeUser())
    return client


class BuildQueryTest(SimpleTestCase):
    today = date(2026, 12, 15)

    def build(self, **params):
        return search.build_query(today=self.today, **params)

    def test_defaults_filter_dev_related_and_sort_latest(self):
        body = self.build()
        self.assertEqual(body["query"]["bool"]["filter"], [{"term": {"is_dev_related": True}}])
        self.assertEqual(body["query"]["bool"]["must"], [{"match_all": {}}])
        self.assertEqual(body["from"], 0)
        self.assertEqual(body["size"], 20)
        self.assertTrue(body["track_total_hits"])
        self.assertEqual(body["sort"][0], {"source_published_at": {"order": "desc", "missing": "_last"}})
        self.assertNotIn("embedding", body["_source"])

    def test_all_filters(self):
        tech = uuid.uuid4()
        body = self.build(
            keyword="해커톤", kind="HACKATHON", technology_ids=[tech], dev_only=False, open_only=True
        )
        filters = body["query"]["bool"]["filter"]
        self.assertIn({"term": {"kind": "HACKATHON"}}, filters)
        self.assertIn({"terms": {"technology_ids": [str(tech)]}}, filters)
        self.assertIn({"range": {"apply_ends_on": {"gte": "2026-12-15"}}}, filters)
        self.assertNotIn({"term": {"is_dev_related": True}}, filters)
        multi = body["query"]["bool"]["must"][0]["multi_match"]
        self.assertEqual(multi["query"], "해커톤")
        self.assertEqual(multi["fields"][0], "source_title^3")
        self.assertNotIn("operator", multi)

    def test_eligibility_field_region_filters(self):
        filters = self.build(eligibility="대학생", field="AI/데이터", region="전국")["query"]["bool"]["filter"]
        self.assertIn({"term": {"eligibility": "대학생"}}, filters)
        self.assertIn({"term": {"field": "AI/데이터"}}, filters)
        self.assertIn({"term": {"region": "전국"}}, filters)

    def test_pagination_offset(self):
        body = self.build(page=3, size=15)
        self.assertEqual((body["from"], body["size"]), (30, 15))

    def test_deadline_sort_uses_script_then_deadline(self):
        sort = self.build(sort="deadline")["sort"]
        self.assertEqual(sort[0]["_script"]["script"]["params"]["today"], 1797292800000)
        self.assertEqual(sort[1], {"apply_ends_on": {"order": "asc", "missing": "_last"}})

    def test_to_item_converts_time_to_seoul_and_defaults_technologies(self):
        item = search.to_item(
            {
                "id": "1",
                "source_title": "t",
                "source_published_at": "2026-12-15T06:20:02.000Z",
                "technologies": None,
                "unknown_field": "x",
            }
        )
        self.assertEqual(item["source_published_at"], "2026-12-15T15:20:02+09:00")
        self.assertEqual(item["technologies"], [])
        self.assertEqual(item["eligibility"], [])
        self.assertEqual(item["field"], [])
        self.assertIsNone(item["region"])
        self.assertIsNone(item["organizer"])
        self.assertNotIn("unknown_field", item)


def es_response(sources, total=None):
    return {
        "hits": {
            "total": {"value": len(sources) if total is None else total, "relation": "eq"},
            "hits": [{"_source": source} for source in sources],
        }
    }


class ContestListApiTest(APITestCase):
    def setUp(self):
        self.client = authenticated_client()

    def get(self, params=None, response=None):
        with mock.patch.object(search, "search", return_value=response or es_response([])) as fake:
            result = self.client.get("/api/v1/contests", params or {})
        return result, fake

    def test_list_response_shape_and_meta(self):
        source = {
            "id": "5b6c7d8e-9f0a-4b1c-a2d3-e4f5a6b7c8d9",
            "source_title": "교육 데이터 해커톤",
            "kind": "HACKATHON",
            "summary": None,
            "organizer": None,
            "apply_starts_on": "2026-12-20",
            "apply_ends_on": "2027-01-10",
            "technologies": [{"id": "t1", "name": "Python"}],
            "source_published_at": "2026-12-04T06:08:40.000Z",
        }
        response, _ = self.get({"page": 2, "size": 5}, es_response([source], total=11))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["meta"], {"page": 2, "size": 5, "total": 11})
        item = response.data["data"]["items"][0]
        self.assertEqual(item["source_published_at"], "2026-12-04T15:08:40+09:00")
        self.assertEqual(item["technologies"], [{"id": "t1", "name": "Python"}])
        self.assertIsNone(response.data["error"])

    def test_empty_result_is_200_with_empty_list(self):
        response, _ = self.get()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["data"], {"items": []})
        self.assertEqual(response.data["meta"]["total"], 0)

    def test_query_parameters_reach_elasticsearch(self):
        tech = uuid.uuid4()
        _, fake = self.get(
            {"keyword": "백엔드", "kind": "CONTEST", "technology_ids": f"{tech}, ", "dev_only": "false",
             "open_only": "true", "sort": "deadline", "page": 2, "size": 10}
        )
        body = fake.call_args.args[0]
        filters = body["query"]["bool"]["filter"]
        self.assertIn({"term": {"kind": "CONTEST"}}, filters)
        self.assertIn({"terms": {"technology_ids": [str(tech)]}}, filters)
        self.assertEqual((body["from"], body["size"]), (10, 10))
        self.assertIn("_script", body["sort"][0])

    def test_facet_parameters_reach_elasticsearch(self):
        _, fake = self.get({"eligibility": "대학생", "field": "게임", "region": "서울"})
        filters = fake.call_args.args[0]["query"]["bool"]["filter"]
        self.assertIn({"term": {"eligibility": "대학생"}}, filters)
        self.assertIn({"term": {"field": "게임"}}, filters)
        self.assertIn({"term": {"region": "서울"}}, filters)

    def test_dev_only_defaults_to_true(self):
        _, fake = self.get()
        self.assertIn({"term": {"is_dev_related": True}}, fake.call_args.args[0]["query"]["bool"]["filter"])

    def test_invalid_queries_return_validation_error(self):
        for params in [
            {"kind": "WRONG"},
            {"eligibility": "외계인"},
            {"field": "요리"},
            {"region": "화성"},
            {"sort": "popular"},
            {"page": 0},
            {"size": 101},
            {"technology_ids": "not-a-uuid"},
            {"dev_only": "maybe"},
            {"page": 101, "size": 100},
        ]:
            response, fake = self.get(params)
            self.assertEqual(response.status_code, 400, params)
            self.assertEqual(response.data["error"]["code"], "VALIDATION_ERROR")
            self.assertEqual(len(response.data["error"]["fields"]), 1, params)
            fake.assert_not_called()

    def test_search_failure_returns_503(self):
        for error in [urllib.error.URLError("down"), TimeoutError(), ConnectionRefusedError()]:
            with mock.patch("urllib.request.urlopen", side_effect=error):
                response = self.client.get("/api/v1/contests")
            self.assertEqual(response.status_code, 503)
            self.assertEqual(
                response.data["error"],
                {"code": "SEARCH_UNAVAILABLE", "message": "검색을 잠시 사용할 수 없습니다."},
            )
            self.assertIsNone(response.data["data"])

    def test_login_is_required(self):
        response = APIClient().get("/api/v1/contests")
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.data["error"]["code"], "AUTH_REQUIRED")


class ContestDetailApiTest(APITestCase):
    def setUp(self):
        self.client = authenticated_client()
        self.python = Technology.objects.get(name="Python")
        self.vue = Technology.objects.get(name="Vue")
        self.contest = self.make("백엔드 경진대회", "CONTEST", True, [self.python, self.vue])
        self.unclassified = self.make("미분류 공고", None, None, [])

    def make(self, title, kind, dev, technologies):
        raw = ContestRawItem.objects.create(
            provider="test", external_key=str(uuid.uuid4()), payload={}, collected_at=timezone.now()
        )
        contest = Contest.objects.create(
            raw_item=raw,
            source_title=title,
            source_url=f"https://example.com/{raw.external_key}",
            kind=kind,
            is_dev_related=dev,
            apply_starts_on=date(2026, 12, 1),
            apply_ends_on=timezone.localdate() + timedelta(days=3),
        )
        for technology in technologies:
            ContestTechnology.objects.create(contest=contest, technology=technology)
        return contest

    def test_detail(self):
        response = self.client.get(f"/api/v1/contests/{self.contest.id}")
        self.assertEqual(response.status_code, 200)
        data = response.data["data"]
        self.assertEqual(data["id"], str(self.contest.id))
        self.assertEqual(data["kind"], "CONTEST")
        self.assertIs(data["is_dev_related"], True)
        self.assertEqual(data["source_url"], self.contest.source_url)
        self.assertEqual(data["eligibility"], [])
        self.assertEqual(data["field"], [])
        self.assertIsNone(data["region"])
        self.assertIsNone(data["prize"])
        self.assertEqual([t["name"] for t in data["technologies"]], ["Python", "Vue"])

    def test_detail_shows_unclassified_contest(self):
        response = self.client.get(f"/api/v1/contests/{self.unclassified.id}")
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.data["data"]["kind"])
        self.assertIsNone(response.data["data"]["is_dev_related"])

    def test_detail_hides_deleted_contest(self):
        self.contest.delete()
        response = self.client.get(f"/api/v1/contests/{self.contest.id}")
        self.assertEqual(response.status_code, 404)

    def test_detail_not_found(self):
        response = self.client.get(f"/api/v1/contests/{uuid.uuid4()}")
        self.assertEqual(response.status_code, 404)
        self.assertEqual(
            response.data["error"], {"code": "NOT_FOUND", "message": "공모전이 없습니다."}
        )
