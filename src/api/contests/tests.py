import uuid
from datetime import date, timedelta
from unittest import mock

from django.test import SimpleTestCase
from django.utils import timezone
from rest_framework.test import APIClient, APITestCase

from contests import search
from contests.models import Contest, ContestRawItem, ContestTechnology
from technologies.models import Technology


class FakeUser:
    pk = uuid.UUID(int=1)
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
        self.assertNotIn({"term": {"is_dev_related": True}}, filters)
        multi = body["query"]["bool"]["must"][0]["multi_match"]
        self.assertEqual(multi["query"], "해커톤")
        self.assertEqual(multi["fields"][0], "source_title^3")
        self.assertNotIn("operator", multi)

    def test_open_only_keeps_upcoming_and_undated_contests(self):
        filters = self.build(open_only=True, dev_only=False)["query"]["bool"]["filter"]
        self.assertEqual(
            filters,
            [
                {
                    "bool": {
                        "should": [
                            {"range": {"apply_ends_on": {"gte": "2026-12-15"}}},
                            {"bool": {"must_not": {"exists": {"field": "apply_ends_on"}}}},
                        ],
                        "minimum_should_match": 1,
                    }
                }
            ],
        )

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


def make_contest(title, kind="CONTEST", dev=True, technologies=(), **fields):
    raw = ContestRawItem.objects.create(
        provider="test", external_key=str(uuid.uuid4()), payload={}, collected_at=timezone.now()
    )
    contest = Contest.objects.create(
        raw_item=raw,
        source_title=title,
        source_url=f"https://example.com/{raw.external_key}",
        kind=kind,
        is_dev_related=dev,
        **fields,
    )
    for technology in technologies:
        ContestTechnology.objects.create(contest=contest, technology=technology)
    return contest


class ContestListApiTest(APITestCase):
    def setUp(self):
        self.client = authenticated_client()
        self.python = Technology.objects.get(name="Python")
        self.vue = Technology.objects.get(name="Vue")

    def titles(self, params=None):
        response = self.client.get("/api/v1/contests", params or {})
        self.assertEqual(response.status_code, 200, response.data)
        return [item["source_title"] for item in response.data["data"]["items"]]

    def test_list_does_not_call_elasticsearch(self):
        make_contest("공모전")
        with mock.patch.object(search, "search", side_effect=AssertionError("ES를 읽으면 안 됩니다")):
            with mock.patch("urllib.request.urlopen", side_effect=AssertionError("ES를 읽으면 안 됩니다")):
                self.assertEqual(self.titles(), ["공모전"])

    def test_list_response_shape_and_meta(self):
        make_contest(
            "교육 데이터 해커톤",
            kind="HACKATHON",
            technologies=[self.vue, self.python],
            apply_starts_on=date(2026, 12, 20),
            apply_ends_on=date(2027, 1, 10),
            source_published_at=timezone.now(),
            eligibility=["대학생"],
            field=["AI/데이터"],
            region="서울",
        )
        for index in range(5):
            make_contest(f"다른 공모전 {index}")
        response = self.client.get("/api/v1/contests", {"page": 2, "size": 5})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["meta"], {"page": 2, "size": 5, "total": 6})
        self.assertEqual(len(response.data["data"]["items"]), 1)
        self.assertIsNone(response.data["error"])
        item = self.client.get("/api/v1/contests", {"keyword": "해커톤"}).data["data"]["items"][0]
        self.assertEqual(
            set(item),
            {
                "id", "source_title", "kind", "summary", "organizer", "apply_starts_on", "apply_ends_on",
                "technologies", "eligibility", "field", "region", "source_published_at",
            },
        )
        self.assertEqual(item["apply_starts_on"], "2026-12-20")
        self.assertEqual(item["apply_ends_on"], "2027-01-10")
        self.assertEqual([t["name"] for t in item["technologies"]], ["Python", "Vue"])
        self.assertEqual([t["aliases"] for t in item["technologies"]], [["Python3", "파이썬"], ["Vue.js", "Vue3", "뷰"]])
        self.assertEqual(item["eligibility"], ["대학생"])
        self.assertEqual(item["field"], ["AI/데이터"])
        self.assertEqual(item["region"], "서울")
        self.assertTrue(item["source_published_at"].endswith("+09:00"))

    def test_empty_result_is_200_with_empty_list(self):
        response = self.client.get("/api/v1/contests")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["data"], {"items": []})
        self.assertEqual(response.data["meta"]["total"], 0)

    def test_dev_only_defaults_to_true(self):
        make_contest("개발 공모전", dev=True)
        make_contest("디자인 공모전", dev=False)
        make_contest("미분류 공모전", dev=None)
        self.assertEqual(self.titles(), ["개발 공모전"])
        self.assertCountEqual(
            self.titles({"dev_only": "false"}), ["개발 공모전", "디자인 공모전", "미분류 공모전"]
        )

    def test_deleted_contest_is_hidden(self):
        contest = make_contest("지운 공모전")
        contest.delete()
        self.assertEqual(self.titles(), [])

    def test_kind_filter(self):
        make_contest("대회", kind="CONTEST")
        make_contest("해커톤", kind="HACKATHON")
        self.assertEqual(self.titles({"kind": "HACKATHON"}), ["해커톤"])

    def test_technology_filter_matches_any_without_duplicates(self):
        make_contest("둘 다", technologies=[self.python, self.vue])
        make_contest("파이썬", technologies=[self.python])
        make_contest("없음")
        params = {"technology_ids": f"{self.python.id},{self.vue.id}"}
        response = self.client.get("/api/v1/contests", params)
        self.assertEqual(response.data["meta"]["total"], 2)
        self.assertCountEqual(self.titles(params), ["둘 다", "파이썬"])
        self.assertEqual(self.titles({"technology_ids": str(self.vue.id)}), ["둘 다"])

    def test_facet_filters(self):
        make_contest("대학생 게임 서울", eligibility=["대학생", "일반인"], field=["게임"], region="서울")
        make_contest("누구나 웹 전국", eligibility=["누구나"], field=["웹", "AI/데이터"], region="전국")
        self.assertEqual(self.titles({"eligibility": "대학생"}), ["대학생 게임 서울"])
        self.assertEqual(self.titles({"field": "AI/데이터"}), ["누구나 웹 전국"])
        self.assertEqual(self.titles({"region": "서울"}), ["대학생 게임 서울"])
        self.assertEqual(self.titles({"eligibility": "대학생", "region": "전국"}), [])

    def test_open_only_keeps_deadline_today_and_later(self):
        today = timezone.localdate()
        make_contest("어제 마감", apply_ends_on=today - timedelta(days=1))
        make_contest("오늘 마감", apply_ends_on=today)
        make_contest("마감일 없음")
        make_contest("내일 마감", apply_ends_on=today + timedelta(days=1))
        self.assertCountEqual(self.titles({"open_only": "true"}), ["오늘 마감", "내일 마감"])
        self.assertEqual(len(self.titles()), 4)

    def test_keyword_matches_any_word_in_any_text_field(self):
        make_contest("백엔드 경진대회")
        make_contest("공모전 A", summary="데이터 분석 대회")
        make_contest("공모전 B", source_description="Hackathon 안내")
        make_contest("공모전 C", field_raw="모바일 앱")
        make_contest("공모전 D", prize="상금 100만원")
        make_contest("관계 없음")
        self.assertEqual(self.titles({"keyword": "백엔드"}), ["백엔드 경진대회"])
        self.assertEqual(self.titles({"keyword": "분석"}), ["공모전 A"])
        self.assertEqual(self.titles({"keyword": "hackathon"}), ["공모전 B"])
        self.assertEqual(self.titles({"keyword": "모바일"}), ["공모전 C"])
        self.assertEqual(self.titles({"keyword": "상금"}), ["공모전 D"])
        self.assertCountEqual(self.titles({"keyword": "백엔드 분석"}), ["백엔드 경진대회", "공모전 A"])
        self.assertEqual(len(self.titles({"keyword": "  "})), 6)

    def test_latest_sort_puts_newest_first_and_missing_last(self):
        now = timezone.now()
        make_contest("오래됨", source_published_at=now - timedelta(days=3))
        make_contest("날짜 없음")
        make_contest("최신", source_published_at=now)
        self.assertEqual(self.titles(), ["최신", "오래됨", "날짜 없음"])

    def test_deadline_sort_orders_open_then_closed_then_undated(self):
        today = timezone.localdate()
        make_contest("지난 마감 가까움", apply_ends_on=today - timedelta(days=1))
        make_contest("마감일 없음")
        make_contest("먼 마감", apply_ends_on=today + timedelta(days=30))
        make_contest("지난 마감 오래됨", apply_ends_on=today - timedelta(days=10))
        make_contest("가까운 마감", apply_ends_on=today + timedelta(days=1))
        self.assertEqual(
            self.titles({"sort": "deadline"}),
            ["가까운 마감", "먼 마감", "지난 마감 오래됨", "지난 마감 가까움", "마감일 없음"],
        )

    def test_pagination_has_no_overlap(self):
        now = timezone.now()
        for index in range(5):
            make_contest(f"공모전 {index}", source_published_at=now - timedelta(days=index))
        first = self.titles({"page": 1, "size": 2})
        second = self.titles({"page": 2, "size": 2})
        third = self.titles({"page": 3, "size": 2})
        self.assertEqual(first + second + third, [f"공모전 {index}" for index in range(5)])

    def test_list_query_count_does_not_grow_with_rows(self):
        for index in range(5):
            make_contest(f"공모전 {index}", technologies=[self.python, self.vue])
        with self.assertNumQueries(4):
            self.client.get("/api/v1/contests")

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
            response = self.client.get("/api/v1/contests", params)
            self.assertEqual(response.status_code, 400, params)
            self.assertEqual(response.data["error"]["code"], "VALIDATION_ERROR")
            self.assertEqual(len(response.data["error"]["fields"]), 1, params)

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
        self.assertEqual([t["aliases"] for t in data["technologies"]], [["Python3", "파이썬"], ["Vue.js", "Vue3", "뷰"]])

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
