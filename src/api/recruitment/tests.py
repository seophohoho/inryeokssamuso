import urllib.error
import uuid
from datetime import date, datetime, timedelta
from datetime import timezone as datetime_timezone
from unittest import mock

from django.utils import timezone
from rest_framework.test import APIClient, APITestCase

from accounts.models import User
from contests.models import Contest, ContestRawItem
from profiles.models import Profile
from recruitment import selectors, services
from recruitment.models import RecruitmentPost, RecruitmentPostTechnology
from technologies.models import Technology, TechnologyAlias

PATH = "/api/v1/recruitment-posts"
CHOICE_PATH = "/api/v1/choices"
MY_PATH = "/api/v1/me/recruitment-posts"


def make_user(name):
    now = timezone.now()
    return User.objects.create(
        login_id=name,
        nickname=name,
        mattermost_username=f"mm_{name}",
        mattermost_verified_at=now,
        privacy_consented_at=now,
    )


def make_contest(title="교육 데이터 해커톤", **values):
    raw = ContestRawItem.objects.create(
        provider="test", external_key=str(uuid.uuid4()), payload={}, collected_at=timezone.now()
    )
    return Contest.objects.create(raw_item=raw, source_title=title, source_url="https://example.com", **values)


def day_from_today(days):
    return timezone.localdate() + timedelta(days=days)


def close_contest(contest):
    Contest.all_objects.filter(pk=contest.pk).update(apply_ends_on=day_from_today(-1))


def make_post(author, **changes):
    values = {"kind": "OTHER", "title": "프론트 구합니다", "description": "설명", "roles": [], "status": "OPEN"}
    return RecruitmentPost.objects.create(author=author, **{**values, **changes})


def dead_index():
    return mock.patch("urllib.request.urlopen", side_effect=urllib.error.URLError("down"))


class ApiCase(APITestCase):
    def setUp(self):
        self.author = make_user("author")
        self.other = make_user("other")
        self.vue = Technology.objects.create(name="Test Vue")
        self.django = Technology.objects.create(name="Test Django")
        self.client = self.client_of(self.author)

    def client_of(self, user):
        client = APIClient()
        client.force_authenticate(user=user)
        return client

    def body(self, **changes):
        return {
            "kind": "PROJECT",
            "title": "교육 데이터 서비스 프론트 구합니다",
            "description": "학습 기록을 분석합니다.",
            "roles": ["프론트엔드"],
            "technology_ids": [str(self.vue.pk)],
            "contest_id": None,
            **changes,
        }

    def assert_error(self, response, status, code, fields=None):
        self.assertEqual(response.status_code, status, response.data)
        self.assertEqual(response.data["error"]["code"], code)
        if fields is not None:
            self.assertEqual(list(response.data["error"]["fields"]), fields)


class LoginRequiredTest(APITestCase):
    def test_every_endpoint_needs_login(self):
        one = f"{PATH}/{uuid.uuid4()}"
        calls = [("get", PATH), ("post", PATH), ("get", MY_PATH), ("get", CHOICE_PATH)]
        calls += [(method, one) for method in ("get", "put", "patch", "delete")]
        for method, path in calls:
            response = getattr(self.client, method)(path, {}, format="json")
            self.assertEqual(response.status_code, 401, (method, path))


class ChoiceApiTest(ApiCase):
    def profile(self, name, **values):
        return Profile.objects.create(user=make_user(name), participation_status="SEEKING", **values)

    def choices(self):
        response = self.client.get(CHOICE_PATH)
        self.assertEqual(response.status_code, 200)
        return response.data["data"]

    def test_nothing_saved_gives_empty_lists(self):
        self.assertEqual(self.choices(), {"post_roles": [], "student_roles": [], "interest_domains": []})

    def test_most_used_values_come_first(self):
        make_post(self.author, roles=["프론트엔드", "백엔드"])
        make_post(self.author, roles=["백엔드"], status="CLOSED")
        make_post(self.author, roles=["디자이너"])
        make_post(self.author, roles=["지운 직무"]).delete()
        self.profile("kim", desired_roles=["백엔드"], interest_domains=["교육", "데이터"])
        self.profile("lee", desired_roles=["백엔드", "풀스택", "보안", "발표자", "PM"], interest_domains=["데이터"])
        self.profile("gone", desired_roles=["탈퇴한 직무"], interest_domains=["탈퇴한 분야"]).user.delete()
        self.assertEqual(
            self.choices(),
            {
                "post_roles": ["백엔드", "디자이너", "프론트엔드"],
                "student_roles": ["백엔드", "PM", "발표자", "보안", "풀스택"],
                "interest_domains": ["데이터", "교육"],
            },
        )

    def test_written_role_shows_right_away(self):
        created = self.client.post(PATH, self.body(roles=["새 직무"]), format="json")
        self.assertEqual(created.status_code, 201)
        self.assertEqual(self.choices()["post_roles"], ["새 직무"])

    def test_choices_come_while_the_search_index_is_down(self):
        make_post(self.author, roles=["백엔드"])
        self.profile("kim", desired_roles=["프론트엔드"], interest_domains=["교육"])
        with dead_index() as index:
            found = self.choices()
        self.assertEqual(found, {"post_roles": ["백엔드"], "student_roles": ["프론트엔드"], "interest_domains": ["교육"]})
        index.assert_not_called()

    def test_each_list_stops_at_the_limit(self):
        make_post(self.author, roles=["가", "나", "다"])
        with mock.patch.object(selectors, "CHOICE_LIMIT", 2):
            self.assertEqual(self.choices()["post_roles"], ["가", "나"])

    def test_query_count_does_not_grow_with_rows(self):
        for number in range(3):
            make_post(self.author, roles=["백엔드", f"직무{number}"])
            self.profile(f"student{number}", desired_roles=["백엔드"], interest_domains=[f"분야{number}"])
        with self.assertNumQueries(3):
            self.choices()


class PostListApiTest(ApiCase):
    def get(self, params=None):
        return self.client.get(PATH, params or {})

    def titles(self, params=None):
        return [item["title"] for item in self.get(params).data["data"]["items"]]

    def write_at(self, minutes, **changes):
        post = make_post(self.author, **changes)
        RecruitmentPost.objects.filter(pk=post.pk).update(created_at=timezone.now() + timedelta(minutes=minutes))
        return post

    def test_items_follow_the_summary_shape(self):
        post = make_post(self.author, kind="PROJECT", description="보이면 안 되는 필드", roles=["프론트엔드"])
        for technology in (self.vue, self.django):
            RecruitmentPostTechnology.objects.create(post=post, technology=technology)
        TechnologyAlias.objects.create(technology=self.django, alias="테스트 장고")
        written = datetime(2026, 12, 15, 5, 30, tzinfo=datetime_timezone.utc)
        RecruitmentPost.objects.filter(pk=post.pk).update(created_at=written)
        response = self.get()
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.data["error"])
        self.assertEqual(response.data["meta"], {"page": 1, "size": 20, "total": 1})
        self.assertEqual(
            response.data["data"]["items"],
            [
                {
                    "id": str(post.pk),
                    "kind": "PROJECT",
                    "title": "프론트 구합니다",
                    "status": "OPEN",
                    "roles": ["프론트엔드"],
                    "technologies": [
                        {"id": str(self.django.pk), "name": "Test Django", "aliases": ["테스트 장고"]},
                        {"id": str(self.vue.pk), "name": "Test Vue", "aliases": []},
                    ],
                    "author": {"user_id": str(self.author.pk), "nickname": "author"},
                    "contest_id": None,
                    "contest_title": None,
                    "contest_url": None,
                    "external_url": None,
                    "created_at": "2026-12-15T14:30:00+09:00",
                }
            ],
        )

    def test_contest_and_typed_address_come_with_the_item(self):
        contest = make_contest()
        make_post(self.author, kind="HACKATHON", title="고른 대회", contest=contest)
        make_post(self.author, kind="CONTEST", title="적은 주소", external_url="https://example.org/contest")
        items = {item["title"]: item for item in self.get().data["data"]["items"]}
        links = ("kind", "contest_id", "contest_title", "contest_url", "external_url")
        self.assertEqual(
            [items["고른 대회"][name] for name in links],
            ["HACKATHON", str(contest.pk), "교육 데이터 해커톤", "https://example.com", None],
        )
        self.assertEqual(
            [items["적은 주소"][name] for name in links],
            ["CONTEST", None, None, None, "https://example.org/contest"],
        )

    def test_contest_title_follows_the_contest(self):
        contest = make_contest("옛 제목")
        make_post(self.author, kind="CONTEST", contest=contest)
        Contest.objects.filter(pk=contest.pk).update(source_title="새 제목")
        self.assertEqual(self.get().data["data"]["items"][0]["contest_title"], "새 제목")
        Contest.objects.filter(pk=contest.pk).delete()
        self.assertEqual(self.get().data["data"]["items"][0]["contest_title"], "새 제목")

    def test_empty_result(self):
        response = self.get()
        self.assertEqual((response.status_code, response.data["data"]), (200, {"items": []}))
        self.assertEqual(response.data["meta"]["total"], 0)

    def test_written_post_shows_right_away(self):
        reader = self.client_of(self.other)

        def seen(**params):
            return [item["title"] for item in reader.get(PATH, params).data["data"]["items"]]

        self.assertEqual(seen(), [])
        created = self.client.post(PATH, self.body(title="새 글"), format="json")
        self.assertEqual(created.status_code, 201)
        one = f"{PATH}/{created.data['data']['id']}"
        self.assertEqual(seen(), ["새 글"])
        self.assertEqual(self.client.put(one, self.body(title="고친 글"), format="json").status_code, 200)
        self.assertEqual(seen(), ["고친 글"])
        self.assertEqual(self.client.patch(one, {"status": "CLOSED"}, format="json").status_code, 200)
        self.assertEqual((seen(), seen(status="CLOSED")), ([], ["고친 글"]))
        self.assertEqual(self.client.delete(one).status_code, 200)
        self.assertEqual(seen(status="CLOSED"), [])

    def test_list_comes_while_the_search_index_is_down(self):
        make_post(self.author, title="교육 서비스")
        with dead_index() as index:
            response = self.get({"keyword": "교육", "sort": "relevance"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual([item["title"] for item in response.data["data"]["items"]], ["교육 서비스"])
        index.assert_not_called()

    def test_author_without_a_nickname_is_shown_as_nameless(self):
        make_post(self.other)
        type(self.other).objects.filter(pk=self.other.pk).update(nickname=None)
        author = self.get().data["data"]["items"][0]["author"]
        self.assertEqual(author, {"user_id": str(self.other.pk), "nickname": "이름 없음"})

    def test_withdrawn_author_is_hidden_and_deleted_post_is_left_out(self):
        make_post(self.other, title="남은 글")
        make_post(self.author, title="지운 글").delete()
        self.other.delete()
        response = self.get()
        self.assertEqual(response.data["meta"]["total"], 1)
        item = response.data["data"]["items"][0]
        self.assertEqual(item["title"], "남은 글")
        self.assertEqual(item["author"], {"user_id": str(self.other.pk), "nickname": "탈퇴한 사용자"})

    def test_every_filter_narrows_the_list(self):
        contest = make_contest()
        match = make_post(self.author, kind="CONTEST", title="match", roles=["백엔드", "AI 엔지니어"], contest=contest)
        RecruitmentPostTechnology.objects.create(post=match, technology=self.django)
        other = make_post(self.author, title="other", roles=["프론트엔드"])
        RecruitmentPostTechnology.objects.create(post=other, technology=self.vue)
        make_post(self.author, title="closed", roles=["백엔드"], status="CLOSED")
        everything = {"role": "AI 엔지니어", "contest_id": str(contest.pk), "technology_ids": str(self.django.pk)}
        for params in [*({name: value} for name, value in everything.items()), {"role": "백엔드"}, everything]:
            with self.subTest(params=params):
                self.assertEqual(self.titles(params), ["match"])
        self.assertEqual(self.titles({"status": "CLOSED"}), ["closed"])
        self.assertEqual(self.titles({"role": "백"}), [])
        self.assertEqual(self.titles({"contest_id": str(uuid.uuid4())}), [])
        self.assertCountEqual(self.titles(), ["match", "other"])

    def test_blank_parameters_are_ignored(self):
        make_post(self.author)
        self.assertEqual(self.titles({"keyword": "", "technology_ids": "", "role": ""}), ["프론트 구합니다"])

    def test_any_of_the_technologies_is_enough(self):
        for title, needed in [("both", [self.vue, self.django]), ("front", [self.vue]), ("none", [])]:
            post = make_post(self.author, title=title)
            for technology in needed:
                RecruitmentPostTechnology.objects.create(post=post, technology=technology)
        either = {"technology_ids": f"{self.vue.pk}, {self.django.pk},"}
        self.assertCountEqual(self.titles(either), ["both", "front"])
        self.assertEqual(self.get(either).data["meta"]["total"], 2)
        self.assertEqual(self.titles({"technology_ids": str(self.django.pk)}), ["both"])

    def test_keyword_needs_only_one_word_in_title_or_description(self):
        make_post(self.author, title="Vue 프론트 구합니다", description="교육 서비스")
        make_post(self.author, title="백엔드 모집", description="결제 API를 만듭니다")
        make_post(self.author, title="디자이너 모집", description="포스터")
        for keyword, expected in [
            ("프론트", ["Vue 프론트 구합니다"]),
            ("vue", ["Vue 프론트 구합니다"]),
            ("api", ["백엔드 모집"]),
            ("  결제  ", ["백엔드 모집"]),
            ("프론트 결제", ["Vue 프론트 구합니다", "백엔드 모집"]),
            ("모집 없는말", ["백엔드 모집", "디자이너 모집"]),
            ("없는말", []),
        ]:
            with self.subTest(keyword=keyword):
                self.assertCountEqual(self.titles({"keyword": keyword}), expected)

    def test_keyword_wildcards_are_plain_text(self):
        make_post(self.author, title="성공률 100% 달성")
        make_post(self.author, title="성공률 100점")
        self.assertEqual(self.titles({"keyword": "100%"}), ["성공률 100% 달성"])
        self.assertEqual(self.titles({"keyword": "_"}), [])

    def test_sort_follows_the_written_time(self):
        for minutes, title in enumerate(["old", "middle", "new"]):
            self.write_at(minutes, title=title, description="교육")
        for params in [{}, {"sort": "latest"}, {"sort": "relevance"}, {"sort": "relevance", "keyword": "교육"}]:
            with self.subTest(params=params):
                self.assertEqual(self.titles(params), ["new", "middle", "old"])
        self.assertEqual(self.titles({"sort": "oldest"}), ["old", "middle", "new"])

    def test_same_time_falls_back_to_id(self):
        posts = [make_post(self.author, title=title) for title in ("a", "b", "c")]
        RecruitmentPost.objects.update(created_at=timezone.now())
        expected = [post.title for post in sorted(posts, key=lambda post: str(post.pk))]
        for sort in ("latest", "oldest"):
            with self.subTest(sort=sort):
                self.assertEqual(self.titles({"sort": sort}), expected)

    def test_page_and_size_cut_the_list(self):
        for minutes, title in enumerate(["e", "d", "c", "b", "a"]):
            self.write_at(minutes, title=title)
        response = self.get({"page": 2, "size": 2})
        self.assertEqual(response.data["meta"], {"page": 2, "size": 2, "total": 5})
        self.assertEqual([item["title"] for item in response.data["data"]["items"]], ["c", "d"])
        self.assertEqual(self.titles({"page": 3, "size": 2}), ["e"])
        self.assertEqual(self.titles({"page": 4, "size": 2}), [])

    def test_query_count_does_not_grow_with_posts(self):
        contest = make_contest()
        for title in ("a", "b", "c"):
            post = make_post(self.author, kind="CONTEST", title=title, description="교육 서비스", contest=contest)
            RecruitmentPostTechnology.objects.create(post=post, technology=self.django)
        for params in [{}, {"keyword": "교육 서비스", "technology_ids": str(self.django.pk)}]:
            with self.subTest(params=params), self.assertNumQueries(4):
                self.assertEqual(len(self.titles(params)), 3)

    def test_invalid_queries(self):
        for params in [
            {"status": "DONE"},
            {"sort": "popular"},
            {"page": 0},
            {"size": 101},
            {"technology_ids": "x"},
            {"contest_id": "x"},
            {"page": 101, "size": 100},
        ]:
            with self.subTest(params=params):
                self.assert_error(self.get(params), 400, "VALIDATION_ERROR", [next(iter(params))])


class CreateTest(ApiCase):
    def create(self, **changes):
        return self.client.post(PATH, self.body(**changes), format="json")

    def test_created_post_is_returned_as_detail(self):
        contest = make_contest()
        response = self.create(
            kind="HACKATHON",
            contest_id=str(contest.pk),
            technology_ids=[str(self.vue.pk), str(self.django.pk), str(self.vue.pk)],
            roles=["프론트엔드", "백엔드", "프론트엔드"],
        )
        self.assertEqual(response.status_code, 201, response.data)
        data = response.data["data"]
        author = {"user_id": str(self.author.pk), "nickname": "author", "mattermost_username": "mm_author"}
        self.assertEqual(data["author"], author)
        self.assertEqual((data["kind"], data["status"]), ("HACKATHON", "OPEN"))
        self.assertEqual(data["roles"], ["프론트엔드", "백엔드"])
        self.assertEqual([item["name"] for item in data["technologies"]], ["Test Django", "Test Vue"])
        self.assertEqual(
            data["contest"],
            {
                "id": str(contest.pk),
                "source_title": "교육 데이터 해커톤",
                "source_url": "https://example.com",
                "apply_ends_on": None,
            },
        )
        self.assertIsNone(data["closed_at"])
        self.assertTrue(data["created_at"].endswith("+09:00"))

    def test_invalid_input(self):
        for changes in [
            {"title": " "},
            {"title": "가" * 101},
            {"roles": None},
            {"technology_ids": ["x"]},
            {"technology_ids": [str(uuid.uuid4())]},
        ]:
            response = self.create(**changes)
            self.assert_error(response, 400, "VALIDATION_ERROR")
            self.assertTrue(next(iter(response.data["error"]["fields"])).startswith(next(iter(changes))))
        self.assertFalse(RecruitmentPost.objects.exists())

    def test_unknown_or_deleted_contest_is_404(self):
        deleted = make_contest()
        deleted.delete()
        for contest_id in [uuid.uuid4(), deleted.pk]:
            self.assert_error(self.create(kind="CONTEST", contest_id=str(contest_id)), 404, "NOT_FOUND")

    def test_closed_contest_is_refused(self):
        closed = make_contest(apply_ends_on=day_from_today(-1))
        for kind in ("CONTEST", "HACKATHON"):
            self.assert_error(self.create(kind=kind, contest_id=str(closed.pk)), 409, "CONTEST_CLOSED")
        self.assertFalse(RecruitmentPost.objects.exists())

    def test_contest_is_open_through_its_last_day_or_without_one(self):
        for ends_on in (day_from_today(0), day_from_today(1), None):
            contest = make_contest(apply_ends_on=ends_on)
            response = self.create(kind="CONTEST", contest_id=str(contest.pk))
            self.assertEqual(response.status_code, 201, response.data)
            self.assertEqual(response.data["data"]["contest"]["apply_ends_on"], ends_on and ends_on.isoformat())

    def test_last_day_ends_at_midnight_in_seoul(self):
        contest = make_contest(apply_ends_on=date(2026, 12, 23))
        for minute, status in [(59, 201), (60, 409)]:
            now = datetime(2026, 12, 23, 14, tzinfo=datetime_timezone.utc) + timedelta(minutes=minute)
            with mock.patch("django.utils.timezone.now", return_value=now):
                response = self.create(kind="CONTEST", contest_id=str(contest.pk))
            self.assertEqual(response.status_code, status, response.data)

    def test_kind_decides_whether_a_contest_is_needed(self):
        contest = str(make_contest().pk)
        for changes, field in [
            ({"kind": "CONTEST"}, "contest_id"),
            ({"kind": "HACKATHON"}, "contest_id"),
            ({"kind": "PROJECT", "contest_id": contest}, "contest_id"),
            ({"kind": "OTHER", "contest_id": contest}, "contest_id"),
            ({"kind": None}, "kind"),
            ({"kind": "EVENT"}, "kind"),
        ]:
            self.assert_error(self.create(**changes), 400, "VALIDATION_ERROR", [field])
        body = self.body()
        del body["kind"]
        self.assert_error(self.client.post(PATH, body, format="json"), 400, "VALIDATION_ERROR", ["kind"])
        both = self.create(kind="CONTEST", title=" ")
        self.assertEqual(set(both.data["error"]["fields"]), {"title", "contest_id"})
        self.assertFalse(RecruitmentPost.objects.exists())

    def test_contest_post_can_carry_a_typed_address(self):
        address = "https://example.com/contests/1?from=board"
        for kind in ("CONTEST", "HACKATHON"):
            data = self.create(kind=kind, external_url=f"  {address} ").data["data"]
            self.assertEqual((data["kind"], data["contest"], data["external_url"]), (kind, None, address))
        self.assertIsNone(self.create(kind="OTHER", external_url="").data["data"]["external_url"])
        self.assertIsNone(self.create().data["data"]["external_url"])

    def test_typed_address_is_checked(self):
        contest = str(make_contest().pk)
        for changes in [
            {"kind": "CONTEST", "external_url": "javascript:alert(1)"},
            {"kind": "CONTEST", "external_url": "example.com/contest"},
            {"kind": "CONTEST", "external_url": "ftp://example.com/contest"},
            {"kind": "CONTEST", "external_url": "https://example.com/" + "a" * 500},
            {"kind": "CONTEST", "external_url": "https://example.com", "contest_id": contest},
            {"kind": "PROJECT", "external_url": "https://example.com"},
            {"kind": "OTHER", "external_url": "https://example.com"},
        ]:
            self.assert_error(self.create(**changes), 400, "VALIDATION_ERROR", ["external_url"])
        self.assertFalse(RecruitmentPost.objects.exists())

    def test_typed_address_may_repeat_a_collected_contest(self):
        contest = make_contest()
        data = self.create(kind="CONTEST", external_url=contest.source_url).data["data"]
        self.assertEqual((data["contest"], data["external_url"]), (None, contest.source_url))

    def test_every_kind_can_be_written(self):
        contest = str(make_contest().pk)
        for kind, contest_id in [("CONTEST", contest), ("HACKATHON", contest), ("PROJECT", None), ("OTHER", None)]:
            response = self.create(kind=kind, contest_id=contest_id)
            self.assertEqual((response.status_code, response.data["data"]["kind"]), (201, kind))

    def test_post_is_rolled_back_when_technologies_fail(self):
        with mock.patch.object(services, "_add_technologies", side_effect=RuntimeError):
            with self.assertRaises(RuntimeError):
                self.create()
        self.assertFalse(RecruitmentPost.objects.exists())


class DetailTest(ApiCase):
    def get(self, post, user=None):
        return self.client_of(user or self.author).get(f"{PATH}/{post.pk}")

    def test_anyone_sees_the_same_post(self):
        post = make_post(self.author)
        mine, theirs = self.get(post).data["data"], self.get(post, self.other).data["data"]
        self.assertEqual(mine, theirs)
        self.assertEqual(
            set(mine),
            {
                "id", "kind", "title", "description", "status", "roles", "technologies", "author", "contest",
                "external_url", "closed_at", "created_at", "updated_at",
            },
        )

    def test_withdrawn_author_is_hidden(self):
        post = make_post(self.author)
        self.author.delete()
        data = self.get(post, self.other).data["data"]
        self.assertEqual(data["author"]["nickname"], "탈퇴한 사용자")
        self.assertIsNone(data["author"]["mattermost_username"])

    def test_missing_or_deleted_post_is_404(self):
        post = make_post(self.author)
        post.delete()
        self.assert_error(self.get(post), 404, "NOT_FOUND")
        self.assert_error(self.client.get(f"{PATH}/{uuid.uuid4()}"), 404, "NOT_FOUND")


class UpdateTest(ApiCase):
    def setUp(self):
        super().setUp()
        self.post = make_post(self.author)
        RecruitmentPostTechnology.objects.create(post=self.post, technology=self.vue)

    def put(self, client=None, **changes):
        return (client or self.client).put(f"{PATH}/{self.post.pk}", self.body(**changes), format="json")

    def test_update_replaces_everything(self):
        response = self.put(title="새 제목", roles=[], technology_ids=[str(self.django.pk)])
        self.assertEqual(response.status_code, 200, response.data)
        data = response.data["data"]
        self.assertEqual((data["kind"], data["title"], data["roles"]), ("PROJECT", "새 제목", []))
        self.assertEqual([item["name"] for item in data["technologies"]], ["Test Django"])

    def test_changing_only_technologies_moves_updated_at(self):
        self.put()
        before = RecruitmentPost.objects.get(pk=self.post.pk).updated_at
        self.put(technology_ids=[])
        self.assertGreater(RecruitmentPost.objects.get(pk=self.post.pk).updated_at, before)

    def test_only_the_author_can_update(self):
        self.assert_error(self.put(self.client_of(self.other)), 403, "FORBIDDEN")
        self.post.delete()
        self.assert_error(self.put(), 404, "NOT_FOUND")

    def test_contest_deleted_after_linking_can_stay(self):
        contest = make_contest()
        linked = {"kind": "CONTEST", "contest_id": str(contest.pk)}
        self.put(**linked)
        contest.delete()
        response = self.put(**linked, title="제목만 수정")
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["data"]["contest"]["id"], str(contest.pk))
        self.assertIsNone(self.put(contest_id=None).data["data"]["contest"])
        self.assert_error(self.put(**linked), 404, "NOT_FOUND")

    def test_post_is_frozen_after_its_contest_closes(self):
        contest = make_contest()
        linked = {"kind": "CONTEST", "contest_id": str(contest.pk)}
        self.put(**linked, title="마감 전")
        close_contest(contest)
        for changes in (linked, {}, {"kind": "CONTEST", "contest_id": str(make_contest().pk)}):
            self.assert_error(self.put(**changes, title="마감 뒤"), 409, "CONTEST_CLOSED")
        contest.delete()
        self.assert_error(self.put(**linked, title="마감 뒤"), 409, "CONTEST_CLOSED")
        self.assert_error(self.put(self.client_of(self.other), **linked), 403, "FORBIDDEN")
        self.assertEqual(RecruitmentPost.objects.get(pk=self.post.pk).title, "마감 전")

    def test_closed_contest_cannot_be_picked_on_update(self):
        closed = make_contest(apply_ends_on=day_from_today(-1))
        self.assert_error(self.put(kind="CONTEST", contest_id=str(closed.pk)), 409, "CONTEST_CLOSED")
        self.assertIsNone(RecruitmentPost.objects.get(pk=self.post.pk).contest_id)

    def test_kind_and_contest_must_agree_on_update(self):
        contest = str(make_contest().pk)
        self.assert_error(self.put(kind="CONTEST"), 400, "VALIDATION_ERROR", ["contest_id"])
        self.assert_error(self.put(contest_id=contest), 400, "VALIDATION_ERROR", ["contest_id"])
        self.assert_error(self.put(external_url="https://example.com"), 400, "VALIDATION_ERROR", ["external_url"])
        self.assertEqual(RecruitmentPost.objects.get(pk=self.post.pk).kind, "OTHER")

    def test_typed_address_and_picked_contest_replace_each_other(self):
        contest = str(make_contest().pk)
        typed = self.put(kind="CONTEST", external_url="https://example.com/a").data["data"]
        self.assertEqual((typed["contest"], typed["external_url"]), (None, "https://example.com/a"))
        picked = self.put(kind="CONTEST", contest_id=contest).data["data"]
        self.assertEqual((picked["contest"]["id"], picked["external_url"]), (contest, None))
        cleared = self.put().data["data"]
        self.assertEqual((cleared["kind"], cleared["contest"], cleared["external_url"]), ("PROJECT", None, None))

    def test_failed_technologies_roll_back_the_post(self):
        with mock.patch.object(services, "_add_technologies", side_effect=RuntimeError):
            with self.assertRaises(RuntimeError):
                self.put(title="바뀌면 안 됨")
        self.assertEqual(RecruitmentPost.objects.get(pk=self.post.pk).title, "프론트 구합니다")
        self.assertEqual(self.post.post_technologies.count(), 1)


class StatusTest(ApiCase):
    def setUp(self):
        super().setUp()
        self.post = make_post(self.author)

    def patch(self, status, client=None):
        return (client or self.client).patch(f"{PATH}/{self.post.pk}", {"status": status}, format="json")

    def test_close_and_reopen(self):
        closed = self.patch("CLOSED").data["data"]
        self.assertEqual((closed["id"], closed["status"]), (str(self.post.pk), "CLOSED"))
        self.assertIsNotNone(closed["closed_at"])
        self.assertEqual(self.patch("OPEN").data["data"], {"id": str(self.post.pk), "status": "OPEN", "closed_at": None})

    def test_post_can_close_but_not_reopen_after_its_contest_closes(self):
        contest = make_contest(apply_ends_on=day_from_today(-1))
        RecruitmentPost.objects.filter(pk=self.post.pk).update(kind="CONTEST", contest=contest)
        self.assertEqual(self.patch("OPEN").status_code, 200)
        self.assertEqual(self.patch("CLOSED").data["data"]["status"], "CLOSED")
        self.assert_error(self.patch("OPEN"), 409, "CONTEST_CLOSED")
        self.assertEqual(RecruitmentPost.objects.get(pk=self.post.pk).status, "CLOSED")

    def test_closing_twice_changes_nothing(self):
        first = self.patch("CLOSED").data["data"]
        before = RecruitmentPost.objects.get(pk=self.post.pk).updated_at
        second = self.patch("CLOSED")
        self.assertEqual((second.status_code, second.data["data"]), (200, first))
        self.assertEqual(RecruitmentPost.objects.get(pk=self.post.pk).updated_at, before)

    def test_errors(self):
        self.assert_error(self.patch("DONE"), 400, "VALIDATION_ERROR", ["status"])
        self.assert_error(self.patch("CLOSED", self.client_of(self.other)), 403, "FORBIDDEN")
        self.post.delete()
        self.assert_error(self.patch("CLOSED"), 404, "NOT_FOUND")


class DeleteTest(ApiCase):
    def test_delete_keeps_the_row(self):
        post = make_post(self.author)
        before = post.updated_at
        self.assert_error(self.client_of(self.other).delete(f"{PATH}/{post.pk}"), 403, "FORBIDDEN")
        response = self.client.delete(f"{PATH}/{post.pk}")
        self.assertEqual((response.status_code, response.data["data"]), (200, None))
        row = RecruitmentPost.all_objects.get(pk=post.pk)
        self.assertIsNotNone(row.deleted_at)
        self.assertGreater(row.updated_at, before)
        self.assertEqual(row.status, "OPEN")
        self.assert_error(self.client.delete(f"{PATH}/{post.pk}"), 404, "NOT_FOUND")


class MyPostsTest(ApiCase):
    def test_only_my_posts_are_listed(self):
        post = make_post(self.author)
        make_post(self.other)
        data = self.client.get(MY_PATH).data
        self.assertEqual(data["meta"], {"page": 1, "size": 20, "total": 1})
        item = data["data"]["items"][0]
        self.assertEqual((item["id"], item["title"], item["status"]), (str(post.pk), "프론트 구합니다", "OPEN"))
        self.assertEqual(set(item), {"id", "title", "status", "created_at"})

    def test_latest_first_with_status_and_pages(self):
        now = timezone.now()
        for number in range(3):
            post = make_post(self.author, title=str(number), status="CLOSED" if number == 0 else "OPEN")
            RecruitmentPost.objects.filter(pk=post.pk).update(created_at=now + timedelta(minutes=number))
        make_post(self.author, title="deleted").delete()

        def titles(**params):
            data = self.client.get(MY_PATH, params).data
            return [item["title"] for item in data["data"]["items"]], data["meta"]["total"]

        self.assertEqual(titles(), (["2", "1", "0"], 3))
        self.assertEqual(titles(status="CLOSED"), (["0"], 1))
        self.assertEqual(titles(page=2, size=2), (["0"], 3))
        self.assert_error(self.client.get(MY_PATH, {"status": "DONE"}), 400, "VALIDATION_ERROR", ["status"])

    def test_query_count_does_not_grow_with_posts(self):
        for _ in range(5):
            make_post(self.author)
        with self.assertNumQueries(2):
            selectors.list_my_posts(self.author.pk)

