import json
import time
import uuid
from unittest import mock

from django.test import SimpleTestCase
from django.utils import timezone
from rest_framework.test import APIClient, APITestCase

from accounts.models import User
from common.exceptions import ApiError
from profiles.models import Profile, ProfileProject, ProfileTechnology
from recommendations import ai, explain, ranking, retrieval, views
from recommendations.models import RecommendationItem, RecommendationRequest
from recruitment.models import RecruitmentPost, RecruitmentPostTechnology
from technologies.models import Technology

PROJECT_ID = str(uuid.uuid4())


class RankingTest(SimpleTestCase):
    def test_overlap_counts_wanted_items_only(self):
        self.assertEqual(ranking.overlap(["a", "b"], ["b", "c"]), 0.5)
        self.assertIsNone(ranking.overlap([], ["a"]))

    def test_score_renormalizes_missing_parts(self):
        self.assertEqual(ranking.score(0.8, None, None), 0.8)
        self.assertEqual(ranking.score(1.0, 0.0, None), round(0.6 / 0.85, 2))
        self.assertEqual(ranking.score(2.0, 1.0, 1.0), 1.0)

    def test_evidence_prefers_texts_with_wanted_words(self):
        source = {
            "user_id": "u1",
            "introduction": "백엔드를 좋아합니다",
            "projects": [
                {"id": "p1", "title": "디자인 툴", "description": "Figma 시안"},
                {"id": "p2", "title": "추천 API", "description": "Django로 만든 서버"},
            ],
            "github_repositories": [{"id": "r1", "name": "books", "description": "django 예제"}],
        }
        evidence = ranking.pick_evidence(ranking.student_evidence_candidates(source), ranking.keywords("Django 백엔드"))
        self.assertEqual([item["source_id"] for item in evidence], ["p2", "r1", "u1"])
        self.assertEqual(evidence[0]["source_type"], "PROFILE_PROJECT")

    def test_evidence_falls_back_to_one_item_without_matches(self):
        source = {"user_id": "u1", "introduction": "소개", "projects": [], "github_repositories": []}
        evidence = ranking.pick_evidence(ranking.student_evidence_candidates(source), {"zzz"})
        self.assertEqual([item["source_type"] for item in evidence], ["PROFILE"])
        self.assertEqual(ranking.pick_evidence([], {"x"}), [])

    def test_template_reason_names_only_matched_facts(self):
        reason = ranking.template_reason("TEAMMATE", ["Django"], ["백엔드"])
        self.assertIn("Django", reason)
        self.assertIn("백엔드", reason)
        self.assertIn("의미", ranking.template_reason("CONTEST", [], []))


class ExplainTest(SimpleTestCase):
    def test_parse_accepts_fenced_json_and_checks_count(self):
        content = '```json\n{"reasons": ["가", "나"]}\n```'
        self.assertEqual(explain.parse_reasons(content, 2), ["가", "나"])
        self.assertIsNone(explain.parse_reasons(content, 3))
        self.assertIsNone(explain.parse_reasons("not json", 1))
        self.assertIsNone(explain.parse_reasons('{"reasons": ["", "x"]}', 2))

    def test_failure_or_bad_answer_uses_fallbacks(self):
        def broken(messages):
            raise ApiError("AI_UNAVAILABLE", "x", 503)

        self.assertEqual(explain.write_reasons("요청", ["a"], ["기본"], chat=broken), ["기본"])
        self.assertEqual(explain.write_reasons("요청", ["a"], ["기본"], chat=lambda m: "?"), ["기본"])
        self.assertEqual(explain.write_reasons("요청", [], [], chat=broken), [])


class AiClientTest(SimpleTestCase):
    def test_missing_key_is_unavailable(self):
        with mock.patch.dict("os.environ", {"OPENAI_API_KEY": ""}):
            with self.assertRaises(ApiError) as caught:
                ai.embed("글")
        self.assertEqual(caught.exception.error_code, "AI_UNAVAILABLE")

    def test_network_error_is_unavailable(self):
        with mock.patch.dict("os.environ", {"ANTHROPIC_API_KEY": "k"}), mock.patch("urllib.request.urlopen", side_effect=OSError()):
            with self.assertRaises(ApiError) as caught:
                ai.chat([])
        self.assertEqual(caught.exception.status_code, 503)

    def test_chat_goes_to_claude_and_embeddings_go_to_openai(self):
        env = {"ANTHROPIC_API_KEY": "claude", "OPENAI_API_KEY": "gpt", "ANTHROPIC_MODEL": ""}
        response = mock.MagicMock()
        response.__enter__.return_value.read.return_value = b'{"data": [{"embedding": [1]}], "choices": [{"message": {"content": "x"}}]}'
        with mock.patch.dict("os.environ", env), mock.patch("urllib.request.urlopen", return_value=response) as opened:
            ai.chat([])
            ai.embed("a")
            self.assertEqual(ai.chat_model(), "claude-haiku-5-5")
        chat_request, embed_request = (call.args[0] for call in opened.call_args_list)
        self.assertEqual((chat_request.full_url, chat_request.get_header("Authorization")), ("https://api.anthropic.com/v1/chat/completions", "Bearer claude"))
        self.assertEqual((embed_request.full_url, embed_request.get_header("Authorization")), ("https://api.openai.com/v1/embeddings", "Bearer gpt"))


def make_user(name):
    now = timezone.now()
    return User.objects.create(
        login_id=name, nickname=name, mattermost_username=name, mattermost_verified_at=now, privacy_consented_at=now
    )


def student_source(user_id, nickname="후보"):
    return {
        "user_id": str(user_id),
        "nickname": nickname,
        "participation_status": "SEEKING",
        "campus": "DAEJEON",
        "cohort": 16,
        "class_no": 1,
        "desired_roles": ["백엔드"],
        "interest_domains": [],
        "technologies": [],
        "technology_ids": [],
        "introduction": "Django를 좋아합니다",
        "projects": [{"id": PROJECT_ID, "title": "추천 API", "description": "Django 서버"}],
        "github_repositories": [],
    }


class RecommendationApiTest(APITestCase):
    def setUp(self):
        self.user = make_user("me")
        self.other = make_user("other")
        self.client = APIClient(SERVER_NAME="localhost")
        self.client.force_authenticate(self.user)
        self.django = Technology.objects.create(name="Django-test")
        self.post = RecruitmentPost.objects.create(
            author=self.user, kind="PROJECT", title="백엔드 구함", description="Django 서버", roles=["백엔드"], status="OPEN"
        )
        RecruitmentPostTechnology.objects.create(post=self.post, technology=self.django)
        self.patches = [
            mock.patch.object(ai, "embed", return_value=[0.1] * 4),
            mock.patch.object(ai, "chat", return_value='{"reasons": ["Django 프로젝트 경험이 있습니다."]}'),
            mock.patch.object(retrieval, "find_students_without_vector", return_value=[]),
        ]
        for patch in self.patches:
            patch.start()
            self.addCleanup(patch.stop)

    def post_request(self, body):
        return self.client.post("/api/v1/recommendations", body, format="json")

    def teammate_body(self, **extra):
        body = {"kind": "TEAMMATE", "conditions": {"roles": ["백엔드"], "technology_ids": [str(self.django.pk)]}}
        body.update(extra)
        return body

    def test_teammate_recommendation_is_saved_and_can_be_read_again(self):
        source = student_source(self.other.pk)
        source["technology_ids"] = [str(self.django.pk)]
        with mock.patch.object(retrieval, "find_students", return_value=[{"similarity": 0.9, "source": source}]) as find:
            response = self.post_request(self.teammate_body(post_id=str(self.post.pk), size=3))
        self.assertEqual(response.status_code, 201)
        self.assertEqual(find.call_args.args[1], self.user.pk)
        data = response.data["data"]
        item = data["items"][0]
        self.assertEqual((data["kind"], item["rank"], item["score"]), ("TEAMMATE", 1, 0.94))
        self.assertEqual(item["match_type"], "EXACT")
        self.assertEqual(find.call_count, 1)
        self.assertEqual(find.call_args.args[3:], (["백엔드"], [str(self.django.pk)]))
        self.assertEqual(item["reason"], "Django 프로젝트 경험이 있습니다.")
        self.assertEqual(item["student"]["nickname"], "후보")
        self.assertEqual(item["evidence"][0], {"source_type": "PROFILE_PROJECT", "source_id": PROJECT_ID, "excerpt": "추천 API: Django 서버"})
        saved = RecommendationRequest.objects.get(pk=data["id"])
        self.assertEqual(saved.status, "SUCCEEDED")
        self.assertEqual(saved.post_id, self.post.pk)
        self.assertEqual(RecommendationItem.objects.get(request=saved).target_user_id, self.other.pk)
        with mock.patch.object(retrieval, "load_sources", return_value={str(self.other.pk): source}):
            again = self.client.get(f"/api/v1/recommendations/{data['id']}")
        self.assertEqual(again.status_code, 200)
        self.assertEqual(again.data["data"]["items"][0]["reason"], item["reason"])

    def test_similar_people_are_added_only_when_asked_and_after_exact_ones(self):
        exact = student_source(self.other.pk, "정확")
        exact["technology_ids"] = [str(self.django.pk)]
        similar = student_source(make_user("similar").pk, "유사")

        def finder(vector, requester_id, size, roles=None, technology_ids=None, exclude_ids=None):
            if roles or technology_ids:
                return [{"similarity": 0.5, "source": exact}]
            self.assertEqual(exclude_ids, [str(self.other.pk)])
            return [{"similarity": 0.95, "source": similar}]

        with mock.patch.object(retrieval, "find_students", side_effect=finder) as find:
            only_exact = self.post_request(self.teammate_body(size=3))
            with_similar = self.post_request(self.teammate_body(size=3, include_similar=True))
        self.assertEqual([item["student"]["nickname"] for item in only_exact.data["data"]["items"]], ["정확"])
        items = with_similar.data["data"]["items"]
        self.assertEqual([(item["rank"], item["match_type"], item["student"]["nickname"]) for item in items], [(1, "EXACT", "정확"), (2, "SIMILAR", "유사")])
        self.assertEqual(find.call_count, 3)
        saved = RecommendationItem.objects.filter(request_id=with_similar.data["data"]["id"]).order_by("rank")
        self.assertEqual([row.match_type for row in saved], ["EXACT", "SIMILAR"])

    def test_exact_people_without_profile_text_follow_the_vector_matches(self):
        written = student_source(self.other.pk, "소개있음")
        written["technology_ids"] = [str(self.django.pk)]
        empty = student_source(make_user("empty").pk, "소개없음")
        empty.update(technology_ids=[str(self.django.pk)], introduction=None, projects=[])
        with mock.patch.object(retrieval, "find_students", return_value=[{"similarity": 0.5, "source": written}]):
            with mock.patch.object(retrieval, "find_students_without_vector", return_value=[{"similarity": 0.0, "source": empty}]) as find:
                with mock.patch.object(ai, "chat", return_value='{"reasons": ["첫 이유", "글의 의미가 가깝습니다."]}'):
                    response = self.post_request(self.teammate_body(size=3))
        items = response.data["data"]["items"]
        self.assertEqual([(item["match_type"], item["student"]["nickname"]) for item in items], [("EXACT", "소개있음"), ("EXACT", "소개없음")])
        self.assertEqual(find.call_args.args[1], 2)
        self.assertTrue(items[1]["reason"].startswith("요청한 조건에 맞습니다."))
        self.assertNotIn("의미", items[1]["reason"])

    def test_similar_is_skipped_when_exact_fills_the_size(self):
        sources = [student_source(make_user(f"exact{index}").pk, f"정확{index}") for index in range(2)]
        hits = [{"similarity": 0.5, "source": source} for source in sources]
        with mock.patch.object(retrieval, "find_students", return_value=hits) as find:
            response = self.post_request(self.teammate_body(size=2, include_similar=True))
        self.assertEqual(find.call_count, 1)
        self.assertEqual(len(response.data["data"]["items"]), 2)

    def test_ties_are_broken_by_evidence_then_id(self):
        weak = student_source(make_user("weak").pk, "약함")
        weak["projects"] = []
        weak["introduction"] = "다른 이야기"
        strong = student_source(make_user("strong").pk, "강함")
        strong["projects"] = [
            {"id": PROJECT_ID, "title": "백엔드 서버", "description": "서버"},
            {"id": str(uuid.uuid4()), "title": "백엔드 도구", "description": "도구"},
        ]
        for source in (weak, strong):
            source["technology_ids"] = [str(self.django.pk)]
        hits = [{"similarity": 0.7, "source": weak}, {"similarity": 0.7, "source": strong}]
        with mock.patch.object(retrieval, "find_students", return_value=hits):
            with mock.patch.object(ai, "chat", return_value='{"reasons": ["가", "나"]}'):
                response = self.post_request(self.teammate_body(size=2))
        self.assertEqual([item["student"]["nickname"] for item in response.data["data"]["items"]], ["강함", "약함"])

    def test_reason_falls_back_when_chat_fails(self):
        source = student_source(self.other.pk)
        with mock.patch.object(ai, "chat", side_effect=ApiError("AI_UNAVAILABLE", "x", 503)):
            with mock.patch.object(retrieval, "find_students", return_value=[{"similarity": 0.5, "source": source}]):
                response = self.post_request(self.teammate_body())
        self.assertEqual(response.status_code, 201)
        self.assertIn("백엔드", response.data["data"]["items"][0]["reason"])

    def test_embedding_failure_returns_503_and_records_failure(self):
        with mock.patch.object(ai, "embed", side_effect=ApiError("AI_UNAVAILABLE", "x", 503)):
            response = self.post_request(self.teammate_body())
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.data["error"]["code"], "AI_UNAVAILABLE")
        self.assertEqual(RecommendationRequest.objects.get().status, "FAILED")

    def test_validation(self):
        for body in [
            {"kind": "WRONG"},
            {"kind": "TEAMMATE"},
            {"kind": "TEAMMATE", "conditions": {"roles": [], "technology_ids": []}},
            self.teammate_body(size=0),
            self.teammate_body(size=21),
            {"kind": "TEAMMATE", "conditions": {"technology_ids": ["x"]}},
            self.teammate_body(include_similar="maybe"),
        ]:
            self.assertEqual(self.post_request(body).status_code, 400, body)
        self.assertEqual(RecommendationRequest.objects.count(), 0)

    def test_other_users_post_is_forbidden_and_missing_post_is_not_found(self):
        foreign = RecruitmentPost.objects.create(
            author=self.other, kind="PROJECT", title="t", description="d", roles=[], status="OPEN"
        )
        self.assertEqual(self.post_request(self.teammate_body(post_id=str(foreign.pk))).status_code, 403)
        self.assertEqual(self.post_request(self.teammate_body(post_id=str(uuid.uuid4()))).status_code, 404)

    def test_team_and_contest_need_a_profile_with_content(self):
        for kind in ("TEAM", "CONTEST"):
            self.assertEqual(self.post_request({"kind": kind}).status_code, 404)
        Profile.objects.create(user=self.user, participation_status="SEEKING", introduction=None)
        self.assertEqual(self.post_request({"kind": "TEAM"}).status_code, 404)

    def test_team_recommendation_returns_post_summary(self):
        profile = Profile.objects.create(
            user=self.user, participation_status="SEEKING", introduction="백엔드 개발", desired_roles=["백엔드"]
        )
        ProfileTechnology.objects.create(profile=profile, technology=self.django)
        ProfileProject.objects.create(profile=profile, title="API", description="Django")
        source = {
            "id": str(self.post.pk),
            "kind": "PROJECT",
            "title": "백엔드 구함",
            "description": "Django 서버",
            "status": "OPEN",
            "roles": ["백엔드"],
            "technologies": [],
            "technology_ids": [str(self.django.pk)],
            "author": {"user_id": str(self.other.pk), "nickname": "other"},
            "created_at": "2026-12-17T01:00:00+00:00",
        }
        with mock.patch.object(retrieval, "find_posts", return_value=[{"similarity": 0.7, "source": source}]):
            with mock.patch.object(ai, "chat", return_value='{"reasons": ["역할과 기술이 맞습니다."]}'):
                response = self.post_request({"kind": "TEAM"})
        self.assertEqual(response.status_code, 201)
        item = response.data["data"]["items"][0]
        self.assertEqual(item["post"]["title"], "백엔드 구함")
        self.assertEqual(item["evidence"][0]["source_type"], "RECRUITMENT_POST")
        self.assertEqual(RecommendationItem.objects.get().target_post_id, self.post.pk)

    def test_only_the_owner_can_read_a_result(self):
        saved = RecommendationRequest.objects.create(
            requester=self.other, kind="CONTEST", conditions={}, model_name="m", status="SUCCEEDED"
        )
        self.assertEqual(self.client.get(f"/api/v1/recommendations/{saved.pk}").status_code, 404)
        self.assertEqual(self.client.get(f"/api/v1/recommendations/{uuid.uuid4()}").status_code, 404)

    def test_login_is_required(self):
        response = APIClient(SERVER_NAME="localhost").post("/api/v1/recommendations", {}, format="json")
        self.assertEqual(response.status_code, 401)


class RecommendationDeadlineTest(APITestCase):
    def setUp(self):
        self.user = make_user("me")
        self.other = make_user("other")
        self.client = APIClient(SERVER_NAME="localhost")
        self.client.force_authenticate(self.user)

    def request_with_delays(self, **delays):
        replies = {
            "embeddings": {"data": [{"embedding": [0.1] * 4}]},
            "_search": {"hits": {"hits": [{"_score": 0.5, "_source": student_source(self.other.pk)}]}},
            "chat": {"choices": [{"message": {"content": '{"reasons": ["모델이 쓴 이유"]}'}}]},
        }
        self.calls = []

        def urlopen(request, timeout):
            name = next(key for key in replies if key in request.full_url)
            self.calls.append(name)
            delay = delays.get(name, 0)
            time.sleep(min(delay, timeout))
            if delay > timeout:
                raise TimeoutError()
            response = mock.MagicMock()
            response.__enter__.return_value.read.return_value = json.dumps(replies[name]).encode()
            return response

        env = {"ANTHROPIC_API_KEY": "k", "OPENAI_API_KEY": "k", "ELASTICSEARCH_URL": "http://search.test"}
        body = {"kind": "TEAMMATE", "conditions": {"roles": ["백엔드"], "technology_ids": []}, "size": 1}
        with mock.patch.dict("os.environ", env), mock.patch("urllib.request.urlopen", side_effect=urlopen):
            with mock.patch.object(views, "DEADLINE_SECONDS", 0.5):
                started = time.monotonic()
                response = self.client.post("/api/v1/recommendations", body, format="json")
        self.assertLess(time.monotonic() - started, 3)
        return response

    def test_slow_embedding_returns_503_and_records_failure(self):
        response = self.request_with_delays(embeddings=10)
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.data["error"]["code"], "AI_UNAVAILABLE")
        self.assertEqual(RecommendationRequest.objects.get().status, "FAILED")

    def test_slow_reason_writing_answers_with_template_reasons(self):
        response = self.request_with_delays(chat=10)
        self.assertEqual(response.status_code, 201)
        self.assertNotEqual(response.data["data"]["items"][0]["reason"], "모델이 쓴 이유")
        self.assertEqual(RecommendationRequest.objects.get().status, "SUCCEEDED")

    def test_reason_writing_is_skipped_when_no_time_is_left(self):
        def slow_find(*args):
            time.sleep(0.6)
            return [{"similarity": 0.5, "source": student_source(self.other.pk)}]

        with mock.patch.object(retrieval, "find_students", side_effect=slow_find):
            response = self.request_with_delays()
        self.assertEqual(response.status_code, 201)
        self.assertEqual(self.calls, ["embeddings"])

    def test_search_does_not_outlast_the_deadline(self):
        response = self.request_with_delays(_search=4)
        self.assertEqual(response.status_code, 503)
        self.assertEqual(RecommendationRequest.objects.get().status, "FAILED")

    def test_deadline_leaves_room_before_the_worker_timeout(self):
        self.assertLess(views.DEADLINE_SECONDS, 30)


class RetrievalQueryTest(SimpleTestCase):
    def test_student_search_filters_seeking_and_excludes_requester(self):
        with mock.patch("common.search.search", return_value={"hits": {"hits": []}}) as fake:
            retrieval.find_students([0.1], "u1", 5)
        body = fake.call_args.args[1]
        knn = body["knn"]
        self.assertEqual(knn["filter"]["bool"]["filter"], [{"term": {"participation_status": "SEEKING"}}])
        self.assertEqual(knn["filter"]["bool"]["must_not"], [{"terms": {"user_id": ["u1"]}}])
        self.assertEqual(knn["k"], 20)
        self.assertNotIn("embedding", body["_source"])
        json.dumps(body)

    def test_exact_search_requires_any_role_and_every_technology(self):
        with mock.patch("common.search.search", return_value={"hits": {"hits": []}}) as fake:
            retrieval.find_students([0.1], "u1", 5, roles=["백엔드", "AI"], technology_ids=["t1", "t2"], exclude_ids=["u2"])
        bool_query = fake.call_args.args[1]["knn"]["filter"]["bool"]
        self.assertIn({"terms": {"desired_roles": ["백엔드", "AI"]}}, bool_query["filter"])
        self.assertIn({"term": {"technology_ids": "t1"}}, bool_query["filter"])
        self.assertIn({"term": {"technology_ids": "t2"}}, bool_query["filter"])
        self.assertEqual(bool_query["must_not"], [{"terms": {"user_id": ["u1", "u2"]}}])

    def test_search_without_vector_keeps_the_exact_conditions(self):
        with mock.patch("common.search.search", return_value={"hits": {"hits": []}}) as fake:
            retrieval.find_students_without_vector("u1", 2, roles=["풀스택"], technology_ids=["t1"])
        body = fake.call_args.args[1]
        self.assertNotIn("knn", body)
        self.assertIn({"terms": {"desired_roles": ["풀스택"]}}, body["query"]["bool"]["filter"])
        self.assertIn({"term": {"technology_ids": "t1"}}, body["query"]["bool"]["filter"])
        self.assertIn({"exists": {"field": "embedding"}}, body["query"]["bool"]["must_not"])
