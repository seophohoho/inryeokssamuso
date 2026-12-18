import urllib.error
import uuid
from datetime import timedelta
from unittest import mock

from django.test import SimpleTestCase
from django.utils import timezone
from rest_framework.test import APIClient, APITestCase

from accounts.models import User
from common import search as elasticsearch
from contests.models import Contest, ContestRawItem
from recruitment import search, selectors, services
from recruitment.models import RecruitmentPost, RecruitmentPostTechnology
from technologies.models import Technology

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


def make_contest(title="교육 데이터 해커톤"):
    raw = ContestRawItem.objects.create(
        provider="test", external_key=str(uuid.uuid4()), payload={}, collected_at=timezone.now()
    )
    return Contest.objects.create(raw_item=raw, source_title=title, source_url="https://example.com")


def make_post(author, **changes):
    values = {"kind": "OTHER", "title": "프론트 구합니다", "description": "설명", "roles": [], "status": "OPEN"}
    return RecruitmentPost.objects.create(author=author, **{**values, **changes})


def es_response(sources, total=None):
    return {
        "hits": {
            "total": {"value": len(sources) if total is None else total},
            "hits": [{"_source": source} for source in sources],
        }
    }


class BuildQueryTest(SimpleTestCase):
    def test_defaults(self):
        body = search.build_query()
        self.assertEqual(body["query"]["bool"]["filter"], [{"term": {"status": "OPEN"}}])
        self.assertEqual(body["query"]["bool"]["must"], [{"match_all": {}}])
        self.assertEqual((body["from"], body["size"], body["track_total_hits"]), (0, 20, True))
        self.assertEqual(body["sort"][0], {"created_at": {"order": "desc", "missing": "_last"}})
        self.assertNotIn("embedding", body["_source"])

    def test_oldest_only_turns_the_date_around(self):
        self.assertEqual(
            search.build_query(sort="oldest")["sort"],
            [{"created_at": {"order": "asc", "missing": "_last"}}, {"id": "asc"}],
        )

    def test_every_filter_and_relevance(self):
        first, second, contest = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
        body = search.build_query(
            keyword="교육",
            technology_ids=[first, second],
            role="프론트엔드",
            status="CLOSED",
            contest_id=contest,
            sort="relevance",
            page=3,
            size=15,
        )
        self.assertEqual(
            body["query"]["bool"]["filter"],
            [
                {"term": {"status": "CLOSED"}},
                {"term": {"roles": "프론트엔드"}},
                {"terms": {"technology_ids": [str(first), str(second)]}},
                {"term": {"contest_id": str(contest)}},
            ],
        )
        self.assertEqual(
            body["query"]["bool"]["must"],
            [{"multi_match": {"query": "교육", "fields": ["title^3", "description"]}}],
        )
        self.assertEqual(body["from"], 30)
        self.assertEqual(body["sort"][0], {"_score": "desc"})
        self.assertIn("created_at", body["sort"][1])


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


def buckets(**names):
    return {"aggregations": {name: {"buckets": [{"key": key} for key in keys]} for name, keys in names.items()}}


class ChoiceApiTest(ApiCase):
    def test_post_and_student_choices_are_listed_apart(self):
        posts = buckets(roles=["프론트엔드"])
        students = buckets(student_roles=["백엔드"], interest_domains=[])
        with mock.patch.object(search, "search", return_value=posts) as ask_posts:
            with mock.patch.object(elasticsearch, "search", return_value=students) as ask_students:
                response = self.client.get(CHOICE_PATH)
        self.assertEqual(
            response.data["data"],
            {"post_roles": ["프론트엔드"], "student_roles": ["백엔드"], "interest_domains": []},
        )
        self.assertEqual(ask_posts.call_args.args[0]["aggs"]["roles"]["terms"], {"field": "roles", "size": 100})
        index, body = ask_students.call_args.args
        self.assertEqual(index, "students")
        self.assertEqual(body["size"], 0)
        self.assertEqual(body["aggs"]["student_roles"]["terms"], {"field": "desired_roles", "size": 100})
        self.assertEqual(body["aggs"]["interest_domains"]["terms"], {"field": "interest_domains", "size": 100})

    def test_search_failure_is_503(self):
        with mock.patch.dict("os.environ", {"ELASTICSEARCH_URL": "http://es"}):
            with mock.patch("urllib.request.urlopen", side_effect=TimeoutError()):
                self.assert_error(self.client.get(CHOICE_PATH), 503, "SEARCH_UNAVAILABLE")


class SearchApiTest(ApiCase):
    source = {
        "id": "c4b7e1a2-9d3f-4a6b-b8c5-2e1f0a9d8c7b",
        "kind": "PROJECT",
        "title": "프론트 구합니다",
        "status": "OPEN",
        "roles": ["프론트엔드"],
        "technologies": [{"id": "t1", "name": "Vue"}],
        "author": {"user_id": "u1", "nickname": "vue_lee"},
        "contest_id": None,
        "created_at": "2026-12-15T05:30:00.000Z",
    }

    def test_response_shape(self):
        with mock.patch.object(search, "search", return_value=es_response([self.source], total=11)):
            response = self.client.get(PATH, {"page": 2, "size": 5})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["meta"], {"page": 2, "size": 5, "total": 11})
        self.assertEqual(
            response.data["data"]["items"],
            [
                {
                    **self.source,
                    "contest_title": None,
                    "contest_url": None,
                    "external_url": None,
                    "created_at": "2026-12-15T14:30:00+09:00",
                }
            ],
        )

    def test_contest_link_comes_with_the_item(self):
        contest = {"contest_id": "c1", "contest_title": "해커톤", "contest_url": "https://example.com"}
        linked = {**self.source, "kind": "HACKATHON", **contest}
        with mock.patch.object(search, "search", return_value=es_response([linked])) as fake:
            item = self.client.get(PATH).data["data"]["items"][0]
        self.assertEqual((item["kind"], item["contest_url"]), ("HACKATHON", "https://example.com"))
        self.assertLessEqual({"kind", "contest_url", "external_url"}, set(fake.call_args.args[0]["_source"]))

    def test_empty_result(self):
        with mock.patch.object(search, "search", return_value=es_response([])):
            response = self.client.get(PATH)
        self.assertEqual((response.status_code, response.data["data"]), (200, {"items": []}))

    def test_parameters_reach_elasticsearch(self):
        with mock.patch.object(search, "search", return_value=es_response([])) as fake:
            self.client.get(
                PATH,
                {
                    "keyword": "교육",
                    "technology_ids": f"{self.vue.pk}, {self.django.pk},",
                    "role": "백엔드",
                    "contest_id": str(uuid.uuid4()),
                    "sort": "relevance",
                },
            )
        body = fake.call_args.args[0]
        self.assertIn(
            {"terms": {"technology_ids": [str(self.vue.pk), str(self.django.pk)]}}, body["query"]["bool"]["filter"]
        )
        self.assertEqual(len(body["query"]["bool"]["filter"]), 4)
        self.assertEqual(body["sort"][0], {"_score": "desc"})

    def test_every_sort_is_accepted(self):
        for sort in ("latest", "oldest", "relevance"):
            with mock.patch.object(search, "search", return_value=es_response([])) as fake:
                response = self.client.get(PATH, {"sort": sort})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(fake.call_args.args[0]["sort"], search.SORTS[sort])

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
            with mock.patch.object(search, "search") as fake:
                response = self.client.get(PATH, params)
            self.assert_error(response, 400, "VALIDATION_ERROR", [next(iter(params))])
            fake.assert_not_called()

    def test_search_failure_is_503(self):
        missing_index = urllib.error.HTTPError("http://es", 404, "missing", {}, None)
        for error in [urllib.error.URLError("down"), TimeoutError(), ConnectionRefusedError(), missing_index]:
            with mock.patch.dict("os.environ", {"ELASTICSEARCH_URL": "http://es"}):
                with mock.patch("urllib.request.urlopen", side_effect=error):
                    response = self.client.get(PATH)
            self.assert_error(response, 503, "SEARCH_UNAVAILABLE")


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
            {"id": str(contest.pk), "source_title": "교육 데이터 해커톤", "source_url": "https://example.com"},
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

