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
PROFILE_URL = "/api/v1/me/profile"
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

    def get(self, params=None):
        return self.client.get(LIST_URL, params or {})

    def names(self, params=None):
        return [item["nickname"] for item in self.get(params).data["data"]["items"]]

    def touch(self, user, minutes):
        Profile.objects.filter(user=user).update(updated_at=timezone.now() + timedelta(minutes=minutes))

    def test_items_follow_the_summary_contract(self):
        student = make_user(
            "api_kim",
            introduction="보이면 안 되는 필드",
            desired_roles=["백엔드"],
            campus="DAEJEON",
            cohort=16,
            class_no=2,
        )
        vue, django = Technology.objects.get(name="Vue"), Technology.objects.get(name="Django")
        for technology in (vue, django):
            ProfileTechnology.objects.create(profile=student.profile, technology=technology)
        response = self.get()
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.data["error"])
        self.assertEqual(response.data["meta"], {"page": 1, "size": 20, "total": 1})
        self.assertEqual(
            response.data["data"]["items"],
            [
                {
                    "user_id": str(student.pk),
                    "nickname": "api_kim",
                    "photo_url": None,
                    "participation_status": "SEEKING",
                    "campus": "DAEJEON",
                    "cohort": 16,
                    "class_no": 2,
                    "desired_roles": ["백엔드"],
                    "interest_domains": [],
                    "technologies": [
                        {"id": str(django.pk), "name": "Django", "aliases": ["장고"]},
                        {"id": str(vue.pk), "name": "Vue", "aliases": ["Vue.js", "Vue3", "뷰"]},
                    ],
                }
            ],
        )
        self.assertEqual(set(response.data["data"]["items"][0]), SUMMARY_FIELDS | {"photo_url"})

    def test_empty_result(self):
        response = self.get()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["data"], {"items": []})
        self.assertEqual(response.data["meta"]["total"], 0)

    def test_viewer_withdrawn_and_profileless_students_are_left_out(self):
        make_user("shown")
        make_user("no_profile", with_profile=False)
        make_user("withdrawn").delete()
        response = self.get()
        self.assertEqual(self.names(), ["shown"])
        self.assertEqual(response.data["meta"]["total"], 1)

    def test_list_does_not_read_the_search_index(self):
        make_user("fresh")
        error = ApiError("SEARCH_UNAVAILABLE", "검색을 잠시 사용할 수 없습니다.", 503)
        with mock.patch.object(search, "search", side_effect=error) as fake:
            response = self.get({"participation_status": "SEEKING", "keyword": "fresh"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual([item["nickname"] for item in response.data["data"]["items"]], ["fresh"])
        fake.assert_not_called()

    def test_participation_change_shows_right_away(self):
        student = make_user("api_kim")
        owner = APIClient()
        owner.force_authenticate(user=student)
        seeking = {"participation_status": "SEEKING"}
        self.assertEqual(self.names(seeking), ["api_kim"])
        turned_off = owner.patch(PROFILE_URL, {"participation_status": "NOT_SEEKING"}, format="json")
        self.assertEqual(turned_off.status_code, 200)
        self.assertEqual(self.names(seeking), [])
        self.assertEqual(self.names({"participation_status": "NOT_SEEKING"}), ["api_kim"])
        turned_on = owner.patch(PROFILE_URL, seeking, format="json")
        self.assertEqual(turned_on.status_code, 200)
        self.assertEqual(self.names(seeking), ["api_kim"])

    def test_every_filter_narrows_the_list(self):
        everything = {"campus": "DAEJEON", "cohort": 16, "class_no": 2}
        make_user("match", desired_roles=["백엔드", "AI 엔지니어"], interest_domains=["교육"], **everything)
        make_user("other", desired_roles=["프론트엔드"], interest_domains=["게임"], campus="SEOUL", cohort=15, class_no=3)
        make_user("in_team", participation_status="IN_TEAM")
        for params in [
            {"desired_role": "백엔드"},
            {"interest_domain": "교육"},
            {"campus": "DAEJEON"},
            {"cohort": 16},
            {"class_no": 2},
            {"desired_role": "AI 엔지니어", "interest_domain": "교육", **everything},
        ]:
            with self.subTest(params=params):
                self.assertEqual(self.names(params), ["match"])
        self.assertEqual(self.names({"participation_status": "IN_TEAM"}), ["in_team"])
        self.assertEqual(self.names({"desired_role": "백"}), [])

    def test_blank_parameters_are_ignored(self):
        make_user("api_kim")
        blank = {"keyword": "", "technology_ids": "", "participation_status": "", "desired_role": "", "interest_domain": ""}
        self.assertEqual(self.names(blank), ["api_kim"])

    def test_any_of_the_technologies_is_enough(self):
        django, vue, docker = (Technology.objects.get(name=name) for name in ("Django", "Vue", "Docker"))
        for name, owned in [("both", [django, vue]), ("back", [django]), ("front", [vue]), ("none", [])]:
            profile = make_user(name).profile
            for technology in owned:
                ProfileTechnology.objects.create(profile=profile, technology=technology)
        self.assertCountEqual(self.names({"technology_ids": f"{django.pk},{vue.pk}"}), ["both", "back", "front"])
        self.assertCountEqual(self.names({"technology_ids": f"{django.pk}, "}), ["both", "back"])
        self.assertEqual(self.names({"technology_ids": str(docker.pk)}), [])
        self.assertEqual(self.get({"technology_ids": f"{django.pk},{vue.pk}"}).data["meta"]["total"], 3)

    def test_keyword_needs_every_word_across_text_fields(self):
        writer = make_user("Api_Kim", introduction="추천 서비스를 만듭니다.")
        builder = make_user("builder", introduction="백엔드 개발자")
        ProfileProject.objects.create(profile=builder.profile, title="도서 추천", description="검색 API")
        ProfileProject.objects.create(profile=writer.profile, title="지운 프로젝트", description="결제").delete()
        for keyword, expected in [
            ("추천", ["Api_Kim", "builder"]),
            ("추천 서비스", ["Api_Kim"]),
            ("api_kim 서비스", ["Api_Kim"]),
            ("백엔드 도서 api", ["builder"]),
            ("추천 결제", []),
            ("결제", []),
            ("없는말", []),
        ]:
            with self.subTest(keyword=keyword):
                self.assertCountEqual(self.names({"keyword": keyword}), expected)

    def test_keyword_wildcards_are_plain_text(self):
        make_user("plain", introduction="성공률 100% 달성")
        make_user("other", introduction="성공률 100점")
        self.assertEqual(self.names({"keyword": "100%"}), ["plain"])
        self.assertEqual(self.names({"keyword": "_"}), [])

    def test_latest_profile_comes_first_whatever_the_sort(self):
        for minutes, name in enumerate(["old", "middle", "new"]):
            self.touch(make_user(name, introduction="추천"), minutes)
        for params in [{}, {"sort": "latest"}, {"sort": "relevance"}, {"keyword": "추천"}]:
            with self.subTest(params=params):
                self.assertEqual(self.names(params), ["new", "middle", "old"])

    def test_same_time_falls_back_to_user_id(self):
        users = [make_user(name) for name in ("a", "b", "c")]
        Profile.objects.update(updated_at=timezone.now())
        expected = [user.nickname for user in sorted(users, key=lambda user: str(user.pk))]
        self.assertEqual(self.names(), expected)

    def test_page_and_size_cut_the_list(self):
        for minutes, name in enumerate(["e", "d", "c", "b", "a"]):
            self.touch(make_user(name), minutes)
        response = self.get({"page": 2, "size": 2})
        self.assertEqual(response.data["meta"], {"page": 2, "size": 2, "total": 5})
        self.assertEqual([item["nickname"] for item in response.data["data"]["items"]], ["c", "d"])
        self.assertEqual(self.names({"page": 3, "size": 2}), ["e"])
        self.assertEqual(self.names({"page": 4, "size": 2}), [])

    def test_query_count_does_not_grow_with_students(self):
        django = Technology.objects.get(name="Django")
        for name in ("a", "b", "c"):
            profile = make_user(name, introduction="추천 서비스").profile
            ProfileTechnology.objects.create(profile=profile, technology=django)
        for params in [{}, {"keyword": "추천 서비스", "technology_ids": str(django.pk)}]:
            with self.subTest(params=params), self.assertNumQueries(4):
                self.assertEqual(len(self.names(params)), 3)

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
                response = self.get(params)
                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.data["error"]["code"], "VALIDATION_ERROR")
                self.assertEqual(set(response.data["error"]["fields"]), {field})

    def test_login_is_required(self):
        for url in [LIST_URL, f"{LIST_URL}/{self.viewer.pk}"]:
            response = APIClient().get(url)
            self.assertEqual(response.status_code, 401)
            self.assertEqual(response.data["error"]["code"], "AUTH_REQUIRED")


class NamelessStudentTest(APITestCase):
    def setUp(self):
        self.client.force_authenticate(make_user("viewer"))
        self.nameless = make_user("nameless")
        User.objects.filter(pk=self.nameless.pk).update(nickname=None)

    def test_list_and_detail_show_a_name_instead_of_null(self):
        items = self.client.get(LIST_URL).data["data"]["items"]
        self.assertEqual([item["nickname"] for item in items], ["이름 없음"])
        detail = self.client.get(f"{LIST_URL}/{self.nameless.pk}").data["data"]
        self.assertEqual(detail["nickname"], "이름 없음")

    def test_keyword_search_does_not_break(self):
        self.assertEqual(self.client.get(LIST_URL, {"keyword": "없는말"}).data["data"]["items"], [])

    def test_search_index_result_shows_a_name_instead_of_null(self):
        self.assertEqual(student_search.to_item({"user_id": "u1", "nickname": None})["nickname"], "이름 없음")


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
                "photo_url": None,
                "mattermost_username": "api_kim",
                "introduction": "API 설계를 좋아합니다.",
                "participation_status": "SEEKING",
                "campus": "DAEJEON",
                "cohort": None,
                "class_no": None,
                "desired_roles": ["백엔드"],
                "interest_domains": ["교육", "데이터"],
                "technologies": [{"id": str(technology.pk), "name": "Django", "aliases": ["장고"]}],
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
                "popularity": 0,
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
            {
                "login": "example-kim",
                "last_synced_at": None,
                "total_contributions": 0,
                "contributions": [],
                "repositories": [],
            },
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
        for days_ago, count in [(0, 1), (3, 0), (364, 10), (365, 100)]:
            GithubDailyContribution.objects.create(
                github_account=account,
                contributed_on=today - timedelta(days=days_ago),
                contribution_count=count,
                collected_at=timezone.now(),
            )
        github = self.get().data["data"]["github"]
        self.assertEqual(github["total_contributions"], 11)
        self.assertEqual(
            github["contributions"],
            [
                {"date": (today - timedelta(days=364)).isoformat(), "count": 10},
                {"date": today.isoformat(), "count": 1},
            ],
        )

    def test_selector_returns_none_for_unknown_student(self):
        self.assertIsNone(student_selectors.get_student_detail(uuid.uuid4()))
