import uuid
from datetime import date, datetime, timedelta
from datetime import timezone as datetime_timezone
from unittest import mock

from django.test import SimpleTestCase
from django.utils import timezone
from rest_framework.test import APIClient, APITestCase

from accounts.models import User
from common import search
from common.exceptions import ApiError
from github_data.models import GithubAccount, GithubDailyContribution, GithubRepository
from profiles import student_search, student_selectors
from profiles.models import Profile, ProfileProject, ProfileTechnology
from technologies.models import Technology

LIST_URL = "/api/v1/students"
SUMMARY_FIELDS = {
    "user_id",
    "nickname",
    "participation_status",
    "campus",
    "cohort",
    "class_no",
    "desired_roles",
    "interest_domains",
    "technologies",
}


def make_user(name, with_profile=True, **profile):
    now = timezone.now()
    user = User.objects.create(
        login_id=name, nickname=name, mattermost_username=name, mattermost_verified_at=now, privacy_consented_at=now
    )
    if with_profile:
        Profile.objects.create(user=user, **{"participation_status": "SEEKING", **profile})
    return user


def es_response(sources=(), total=None):
    return {
        "hits": {
            "total": {"value": len(sources) if total is None else total, "relation": "eq"},
            "hits": [{"_source": source} for source in sources],
        }
    }


class BuildQueryTest(SimpleTestCase):
    viewer_id = uuid.uuid4()

    def build(self, **params):
        return student_search.build_query(viewer_id=self.viewer_id, **params)

    def test_defaults(self):
        body = self.build()
        self.assertEqual(
            body["query"]["bool"],
            {
                "must": [{"match_all": {}}],
                "filter": [],
                "must_not": [{"term": {"user_id": str(self.viewer_id)}}],
            },
        )
        self.assertEqual((body["from"], body["size"]), (0, 20))
        self.assertTrue(body["track_total_hits"])
        self.assertEqual(body["sort"], [{"updated_at": "desc"}, {"user_id": "asc"}])
        self.assertEqual(set(body["_source"]), SUMMARY_FIELDS)

    def test_viewer_is_required(self):
        with self.assertRaises(TypeError):
            student_search.build_query()

    def test_every_filter_is_applied(self):
        technologies = [uuid.uuid4(), uuid.uuid4()]
        body = self.build(
            technology_ids=technologies,
            participation_status="SEEKING",
            desired_role="백엔드",
            interest_domain="교육",
            campus="DAEJEON",
            cohort=16,
            class_no=2,
        )
        self.assertCountEqual(
            body["query"]["bool"]["filter"],
            [
                {"terms": {"technology_ids": [str(item) for item in technologies]}},
                {"term": {"participation_status": "SEEKING"}},
                {"term": {"desired_roles": "백엔드"}},
                {"term": {"interest_domains": "교육"}},
                {"term": {"campus": "DAEJEON"}},
                {"term": {"cohort": 16}},
                {"term": {"class_no": 2}},
            ],
        )

    def test_keyword_needs_every_word_across_text_fields(self):
        multi_match = self.build(keyword="추천 서비스")["query"]["bool"]["must"][0]["multi_match"]
        self.assertEqual(multi_match["query"], "추천 서비스")
        self.assertEqual(
            {field.split("^")[0] for field in multi_match["fields"]},
            {"nickname", "introduction", "projects.title", "projects.description"},
        )
        self.assertEqual((multi_match["type"], multi_match["operator"]), ("cross_fields", "and"))

    def test_keyword_changes_the_default_sort_only(self):
        relevance = self.build(sort="relevance")["sort"]
        latest = self.build(sort="latest")["sort"]
        self.assertEqual(self.build(keyword="추천")["sort"], relevance)
        self.assertEqual(self.build(keyword="")["sort"], latest)
        self.assertEqual(self.build(keyword="추천", sort="latest")["sort"], latest)

    def test_relevance_falls_back_to_latest_on_equal_scores(self):
        self.assertEqual(
            self.build(sort="relevance")["sort"], [{"_score": "desc"}, {"updated_at": "desc"}, {"user_id": "asc"}]
        )

    def test_page_becomes_offset(self):
        body = self.build(page=3, size=15)
        self.assertEqual((body["from"], body["size"]), (30, 15))


class StudentListApiTest(APITestCase):
    def setUp(self):
        self.viewer = make_user("viewer")
        self.client = APIClient()
        self.client.force_authenticate(user=self.viewer)

    def get(self, params=None, response=None):
        with mock.patch.object(search, "search", return_value=response or es_response()) as fake:
            return self.client.get(LIST_URL, params or {}), fake

    def test_items_follow_the_summary_contract(self):
        source = {
            "user_id": str(uuid.uuid4()),
            "nickname": "api_kim",
            "participation_status": "SEEKING",
            "desired_roles": ["백엔드"],
            "technologies": [{"id": str(uuid.uuid4()), "name": "Django"}],
            "introduction": "보이면 안 되는 필드",
        }
        response, _ = self.get({"page": 2, "size": 5}, es_response([source], total=6))
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.data["error"])
        self.assertEqual(response.data["meta"], {"page": 2, "size": 5, "total": 6})
        item = response.data["data"]["items"][0]
        self.assertEqual(set(item), SUMMARY_FIELDS)
        self.assertEqual(item["desired_roles"], ["백엔드"])
        self.assertEqual(item["interest_domains"], [])

    def test_empty_result(self):
        response, _ = self.get()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["data"], {"items": []})
        self.assertEqual(response.data["meta"]["total"], 0)

    def test_parameters_reach_elasticsearch(self):
        technology_id = uuid.uuid4()
        _, fake = self.get(
            {
                "keyword": "추천",
                "technology_ids": f"{technology_id}, ",
                "participation_status": "IN_TEAM",
                "desired_role": "백엔드",
                "interest_domain": "교육",
                "sort": "relevance",
                "page": 2,
                "size": 10,
            }
        )
        index, body = fake.call_args.args
        self.assertEqual(index, "students")
        self.assertEqual(
            body,
            student_search.build_query(
                viewer_id=self.viewer.pk,
                keyword="추천",
                technology_ids=[technology_id],
                participation_status="IN_TEAM",
                desired_role="백엔드",
                interest_domain="교육",
                sort="relevance",
                page=2,
                size=10,
            ),
        )

    def test_blank_parameters_are_ignored(self):
        _, fake = self.get(
            {"keyword": "", "technology_ids": "", "participation_status": "", "desired_role": "", "interest_domain": ""}
        )
        self.assertEqual(fake.call_args.args[1], student_search.build_query(viewer_id=self.viewer.pk))

    def test_default_sort_follows_the_keyword(self):
        for params in [{}, {"keyword": "추천"}, {"keyword": "추천", "sort": "latest"}]:
            with self.subTest(params=params):
                _, fake = self.get(params)
                expected = student_search.build_query(viewer_id=self.viewer.pk, **params)
                self.assertEqual(fake.call_args.args[1]["sort"], expected["sort"])

    def test_affiliation_filters(self):
        _, fake = self.get({"campus": "DAEJEON", "cohort": 16, "class_no": 2})
        self.assertEqual(
            fake.call_args.args[1]["query"]["bool"]["filter"],
            [{"term": {"campus": "DAEJEON"}}, {"term": {"cohort": 16}}, {"term": {"class_no": 2}}],
        )

    def test_invalid_parameters(self):
        for field, params in [
            ("participation_status", {"participation_status": "WRONG"}),
            ("campus", {"campus": "MOON"}),
            ("cohort", {"cohort": 1}),
            ("class_no", {"class_no": "x"}),
            ("sort", {"sort": "popular"}),
            ("page", {"page": 0}),
            ("size", {"size": 101}),
            ("technology_ids", {"technology_ids": "not-a-uuid"}),
            ("page", {"page": 101, "size": 100}),
        ]:
            with self.subTest(params=params):
                response, fake = self.get(params)
                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.data["error"]["code"], "VALIDATION_ERROR")
                self.assertEqual(set(response.data["error"]["fields"]), {field})
                fake.assert_not_called()

    def test_search_failure_returns_503(self):
        error = ApiError("SEARCH_UNAVAILABLE", "검색을 잠시 사용할 수 없습니다.", 503)
        with mock.patch.object(search, "search", side_effect=error):
            response = self.client.get(LIST_URL)
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.data["error"]["code"], "SEARCH_UNAVAILABLE")

    def test_login_is_required(self):
        for url in [LIST_URL, f"{LIST_URL}/{self.viewer.pk}"]:
            response = APIClient().get(url)
            self.assertEqual(response.status_code, 401)
            self.assertEqual(response.data["error"]["code"], "AUTH_REQUIRED")


class StudentDetailApiTest(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.client.force_authenticate(user=make_user("viewer"))
        self.student = make_user(
            "api_kim",
            introduction="API 설계를 좋아합니다.",
            desired_roles=["백엔드"],
            interest_domains=["교육", "데이터"],
            campus="DAEJEON",
        )

    def get(self, user_id=None):
        return self.client.get(f"{LIST_URL}/{user_id or self.student.pk}")

    def link_github(self, **values):
        defaults = {"login": "example-kim", "consented_at": timezone.now()}
        return GithubAccount.objects.create(user=self.student, **{**defaults, **values})

    def add_repository(self, account, repo_id, name, **values):
        defaults = {"html_url": f"https://github.com/example/{name}", "is_fork": False, "is_archived": False}
        return GithubRepository.objects.create(
            github_account=account, github_repo_id=repo_id, name=name, **{**defaults, **values}
        )

    def assert_not_found(self, response):
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.data["error"], {"code": "NOT_FOUND", "message": "교육생이 없습니다."})

    def test_detail_follows_the_contract(self):
        technology = Technology.objects.get(name="Django")
        ProfileTechnology.objects.create(profile=self.student.profile, technology=technology)
        project = ProfileProject.objects.create(
            profile=self.student.profile, title="도서 추천", description="API", started_on=date(2026, 9, 1)
        )
        ProfileProject.objects.create(profile=self.student.profile, title="지운 것", description="-").delete()
        response = self.get()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data["data"],
            {
                "user_id": str(self.student.pk),
                "nickname": "api_kim",
                "mattermost_username": "api_kim",
                "introduction": "API 설계를 좋아합니다.",
                "participation_status": "SEEKING",
                "campus": "DAEJEON",
                "cohort": None,
                "class_no": None,
                "desired_roles": ["백엔드"],
                "interest_domains": ["교육", "데이터"],
                "technologies": [{"id": str(technology.pk), "name": "Django"}],
                "projects": [
                    {
                        "id": str(project.pk),
                        "title": "도서 추천",
                        "description": "API",
                        "role": None,
                        "url": None,
                        "started_on": "2026-09-01",
                        "ended_on": None,
                    }
                ],
                "github": None,
            },
        )

    def test_missing_withdrawn_and_profileless_students_are_not_found(self):
        self.assert_not_found(self.get(uuid.uuid4()))
        self.assert_not_found(self.get(make_user("no_profile", with_profile=False).pk))
        self.student.delete()
        self.assert_not_found(self.get())

    def test_unlinked_github_is_hidden(self):
        self.link_github().delete()
        self.assertIsNone(self.get().data["data"]["github"])

    def test_github_before_the_first_collection(self):
        account = self.link_github()
        GithubDailyContribution.objects.create(
            github_account=account,
            contributed_on=timezone.localdate(),
            contribution_count=7,
            collected_at=timezone.now(),
        )
        self.assertEqual(
            self.get().data["data"]["github"],
            {"login": "example-kim", "last_synced_at": None, "total_contributions": 0, "repositories": []},
        )

    def test_github_shows_own_active_repositories_by_recent_push(self):
        account = self.link_github(last_synced_at=datetime(2026, 12, 14, 18, 0, tzinfo=datetime_timezone.utc))
        pushed_at = datetime(2026, 12, 10, 12, 0, tzinfo=datetime_timezone.utc)
        self.add_repository(account, 1, "never-pushed")
        self.add_repository(account, 2, "old", pushed_at=pushed_at - timedelta(days=1))
        self.add_repository(account, 3, "books", pushed_at=pushed_at, primary_language="Python", topics=["django"])
        self.add_repository(account, 4, "forked", pushed_at=pushed_at, is_fork=True)
        self.add_repository(account, 5, "archived", pushed_at=pushed_at, is_archived=True)
        self.add_repository(account, 6, "removed", pushed_at=pushed_at).delete()
        github = self.get().data["data"]["github"]
        self.assertEqual(github["last_synced_at"], "2026-12-15T03:00:00+09:00")
        self.assertEqual([item["name"] for item in github["repositories"]], ["books", "old", "never-pushed"])
        self.assertEqual(
            github["repositories"][0],
            {
                "name": "books",
                "description": None,
                "primary_language": "Python",
                "topics": ["django"],
                "html_url": "https://github.com/example/books",
                "pushed_at": "2026-12-10T21:00:00+09:00",
            },
        )

    def test_contributions_cover_the_last_365_days(self):
        account = self.link_github(last_synced_at=timezone.now())
        today = timezone.localdate()
        for days_ago, count in [(0, 1), (364, 10), (365, 100)]:
            GithubDailyContribution.objects.create(
                github_account=account,
                contributed_on=today - timedelta(days=days_ago),
                contribution_count=count,
                collected_at=timezone.now(),
            )
        self.assertEqual(self.get().data["data"]["github"]["total_contributions"], 11)

    def test_selector_returns_none_for_unknown_student(self):
        self.assertIsNone(student_selectors.get_student_detail(uuid.uuid4()))
