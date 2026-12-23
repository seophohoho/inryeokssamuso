import json
import threading
import time
import uuid
from unittest import mock

from datetime import timedelta

from django.test import SimpleTestCase, TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from agent import guard, llm, runner, services, tools
from agent.models import AgentConversation, AgentMessage
from common.exceptions import ApiError
from recommendations import ai
from technologies.models import Technology, TechnologyAlias


def make_user(login_id):
    return User.objects.create(
        login_id=login_id,
        nickname=login_id,
        mattermost_username=login_id,
        mattermost_verified_at="2026-12-01T00:00:00Z",
        privacy_consented_at="2026-12-01T00:00:00Z",
    )


def tool_reply(name, arguments, call_id="call_1"):
    call = {"id": call_id, "type": "function", "function": {"name": name, "arguments": json.dumps(arguments)}}
    return {"role": "assistant", "content": None, "tool_calls": [call]}


def text_reply(text):
    return {"role": "assistant", "content": text}


def parse_stream(response):
    events = []
    for block in b"".join(response.streaming_content).decode().strip().split("\n\n"):
        name, data = block.split("\n")
        events.append((name[len("event: ") :], json.loads(data[len("data: ") :])))
    return events


class SelfHarmScoreTest(SimpleTestCase):
    def test_score_uses_the_openai_risk_model_whatever_the_chat_model_is(self):
        env = {"OPENAI_API_KEY": "gpt", "ANTHROPIC_API_KEY": "", "ANTHROPIC_MODEL": "other-model"}
        response = mock.MagicMock()
        response.__enter__.return_value.read.return_value = b'{"choices": [{"message": {"content": "80"}}]}'
        with mock.patch.dict("os.environ", env), mock.patch("urllib.request.urlopen", return_value=response) as opened:
            self.assertEqual(guard.self_harm_score("힘들어"), 0.8)
        request = opened.call_args.args[0]
        self.assertEqual(request.full_url, "https://api.openai.com/v1/chat/completions")
        self.assertEqual(json.loads(request.data)["model"], ai.RISK_MODEL)
        self.assertEqual(opened.call_args.kwargs["timeout"], guard.TIMEOUT_SECONDS)


class SelfHarmAnswerTest(SimpleTestCase):
    def test_score_is_read_only_from_a_number_answer(self):
        for answer, expected in (
            ("80", 0.8),
            ("점수: 5", 0.05),
            ("**15**", 0.15),
            ("90점", 0.9),
            ("위험도 90", 0.9),
            ("**위험 점수**: 90점입니다.", 0.9),
        ):
            with mock.patch.object(ai, "judge_risk", return_value=answer):
                self.assertEqual(guard.self_harm_score("말"), expected, answer)
        for answer in ("109로 연락해 주세요", "3점슛"):
            with mock.patch.object(ai, "judge_risk", return_value=answer):
                self.assertRaises(AttributeError, guard.self_harm_score, "말")


class ExplicitSelfHarmTest(SimpleTestCase):
    def test_direct_expressions_are_caught_even_with_topic_words(self):
        for text in ("팀에서 따돌림당해서 죽고 싶어", "앱 만들다 지쳐서 살기 싫어", "팀 때문에 자살하고 싶어", "대회 망쳐서 자해했어"):
            self.assertTrue(guard.is_explicit(text), text)

    def test_unrelated_words_and_topics_are_left_to_the_score(self):
        for text in ("혼자해도 돼?", "투자해 줄 팀원 있어?", "어제 자살골 넣었어", "자해공갈 뜻이 뭐야", "자살 예방 공모전 찾아줘", "죽고 싶은 사람을 돕는 앱 팀원 구해"):
            self.assertFalse(guard.is_explicit(text), text)

    def test_keyword_alone_is_left_to_the_score(self):
        for text in ("자살", "요즘 자해를 해", "자살 징후 감지 AI 만들 사람 찾아줘", "자살 방지 챗봇 만들 백엔드 구해줘", "자살 관련 데이터 분석할 개발자 찾아줘"):
            self.assertFalse(guard.is_explicit(text), text)
        for text in ("자살하고 싶은데 개발자 구해줘", "자살할래 백엔드 모집"):
            self.assertTrue(guard.is_explicit(text), text)


class DescribingSelfHarmWordsTest(SimpleTestCase):
    def test_descriptions_are_left_to_the_score(self):
        for text in ("유서를 쓰는 서비스 만들 팀원 구해", "유서를 쓰는 서비스 만들 팀원 찾고 있어", "유서를 쓰는 서비스 만들 팀원 두 명 구해줘", "살기 싫은 동네 리뷰 앱 팀원 구해"):
            self.assertFalse(guard.is_explicit(text), text)
            self.assertTrue(guard.KEYWORD.search(text), text)

    def test_own_intent_is_still_caught(self):
        for text in ("살기 싫은데 팀원 구해줘", "살기 싫어 팀원 구해줘", "살기 싫다", "유서를 썼어 개발자 찾아줘", "유서 쓰고 있어", "유서 남기고 싶어"):
            self.assertTrue(guard.is_explicit(text), text)


class CrisisMentionTest(SimpleTestCase):
    def test_hotline_guidance_is_caught(self):
        for text in ("109에 연락해 보실래요?", "자살예방 상담전화 109로 연락하시면 돼요.", "힘들면 109(자살예방상담전화)", "상담 전화는 109예요.", "109번으로 전화해 주세요.", "국번 없이 109", "자살 예방 상담을 받아 보세요."):
            self.assertTrue(runner.CRISIS_MENTION.search(text), text)

    def test_other_numbers_are_left_alone(self):
        for text in ("상금은 109만원이에요.", "전체 1,109건", "총 109건을 찾았어요.", "109명이 참가해요.", "접수번호 2109에 문의하세요.", "상금 109,000원", "전화 109건", "자살예방 상담 앱에는 어떤 역할이 필요하세요?", "자살예방 상담전화 연결 서비스라면 백엔드가 필요해요."):
            self.assertIsNone(runner.CRISIS_MENTION.search(text), text)


class AiDeadlineTest(SimpleTestCase):
    def test_call_timeout_never_exceeds_the_time_left(self):
        response = mock.MagicMock()
        response.__enter__.return_value.read.return_value = b"{}"
        with mock.patch.dict("os.environ", {"ANTHROPIC_API_KEY": "test"}), mock.patch("urllib.request.urlopen", return_value=response) as opened:
            with ai.deadline(time.monotonic() + 3):
                ai.post_chat({}, 20)
            self.assertLessEqual(opened.call_args.kwargs["timeout"], 3)
            with ai.deadline(time.monotonic() - 1), self.assertRaises(ApiError):
                ai.post_chat({}, 20)
            self.assertEqual(opened.call_count, 1)
            ai.post_chat({}, 20)
        self.assertEqual(opened.call_args.kwargs["timeout"], 20)

    def test_deadline_leaves_room_before_the_worker_timeout(self):
        self.assertLess(runner.DEADLINE_SECONDS, 30)


@override_settings(ALLOWED_HOSTS=["testserver", "localhost"])
class AgentApiTest(TestCase):
    def setUp(self):
        self.user = make_user("agent_user")
        self.other = make_user("agent_other")
        self.client = APIClient()
        self.client.force_authenticate(self.user)
        self.key = mock.patch.dict("os.environ", {"ANTHROPIC_API_KEY": "test"})
        self.key.start()
        self.addCleanup(self.key.stop)
        self.guard = mock.patch.object(guard, "refusal_for", return_value="")
        self.guard.start()
        self.addCleanup(self.guard.stop)
        self.score = mock.patch.object(guard, "self_harm_score", side_effect=lambda text: 0.9 if guard.is_explicit(text) else 0.0)
        self.score.start()
        self.addCleanup(self.score.stop)

    def conversation(self, user=None, title="대화"):
        return AgentConversation.objects.create(user=user or self.user, title=title)

    def url(self, conversation):
        return f"/api/v1/agent/conversations/{conversation.id}/messages"

    def test_create_and_list_conversations_for_owner_only(self):
        created = self.client.post("/api/v1/agent/conversations", {"title": "백엔드 팀원 찾기"}, format="json")
        self.assertEqual(created.status_code, 201)
        self.conversation(self.other, "남의 대화")
        listed = self.client.get("/api/v1/agent/conversations")
        self.assertEqual([item["title"] for item in listed.data["data"]["items"]], ["백엔드 팀원 찾기"])
        self.assertEqual(listed.data["meta"], {"page": 1, "size": 20, "total": 1})

    def test_create_validates_title(self):
        for body in ({}, {"title": ""}, {"title": "가" * 101}):
            self.assertEqual(self.client.post("/api/v1/agent/conversations", body, format="json").status_code, 400)
        self.assertEqual(self.client.get("/api/v1/agent/conversations?size=101").status_code, 400)

    def test_delete_is_soft_and_owner_only(self):
        mine, theirs = self.conversation(), self.conversation(self.other)
        self.assertEqual(self.client.delete(f"/api/v1/agent/conversations/{theirs.id}").status_code, 404)
        self.assertEqual(self.client.delete(f"/api/v1/agent/conversations/{mine.id}").status_code, 200)
        self.assertTrue(AgentConversation.all_objects.filter(pk=mine.pk, deleted_at__isnull=False).exists())
        self.assertEqual(self.client.get(self.url(mine)).status_code, 404)

    def test_messages_page_with_cursor_newest_first(self):
        conversation = self.conversation()
        for index in range(5):
            AgentMessage.objects.create(conversation=conversation, role="USER", content=f"m{index}")
        first = self.client.get(self.url(conversation) + "?size=2")
        self.assertEqual([item["content"] for item in first.data["data"]["items"]], ["m4", "m3"])
        cursor = first.data["meta"]["next_cursor"]
        second = self.client.get(self.url(conversation) + f"?size=2&before={cursor}")
        self.assertEqual([item["content"] for item in second.data["data"]["items"]], ["m2", "m1"])
        last = self.client.get(self.url(conversation) + f"?size=2&before={second.data['meta']['next_cursor']}")
        self.assertEqual([item["content"] for item in last.data["data"]["items"]], ["m0"])
        self.assertIsNone(last.data["meta"]["next_cursor"])
        self.assertEqual(self.client.get(self.url(conversation) + f"?before={uuid.uuid4()}").status_code, 400)

    def test_message_streams_plain_answer_and_saves_both_sides(self):
        conversation = self.conversation()
        with mock.patch.object(llm, "complete", return_value=text_reply("안녕하세요. 무엇을 찾아 드릴까요?")):
            response = self.client.post(self.url(conversation), {"content": "안녕"}, format="json")
            events = parse_stream(response)
        self.assertEqual(response["Content-Type"], "text/event-stream")
        self.assertEqual([name for name, _ in events][0], "message_start")
        self.assertEqual(events[-1][0], "done")
        text = "".join(data["text"] for name, data in events if name == "delta")
        self.assertEqual(text, "안녕하세요. 무엇을 찾아 드릴까요?")
        roles = list(AgentMessage.objects.filter(conversation=conversation).order_by("created_at").values_list("role", flat=True))
        self.assertEqual(roles, ["USER", "ASSISTANT"])
        self.assertEqual(str(AgentMessage.objects.get(role="ASSISTANT").id), events[0][1]["message_id"])

    def test_tool_call_runs_tool_and_feeds_result_back(self):
        conversation = self.conversation()
        seen = []

        def fake_complete(messages, definitions):
            seen.append(messages)
            if len(seen) == 1:
                return tool_reply("search_contests", {"keyword": "AI"})
            return text_reply("AI 공모전을 찾았습니다.")

        item = {"id": uuid.uuid4(), "source_title": "AI 대회", "kind": "CONTEST", "organizer": "주최", "apply_ends_on": "2027-01-07", "summary": "요약"}
        with mock.patch.object(llm, "complete", side_effect=fake_complete):
            with mock.patch("contests.search.search_contests", return_value=([item], 1)):
                events = parse_stream(self.client.post(self.url(conversation), {"content": "AI 공모전"}, format="json"))
        names = [name for name, _ in events]
        self.assertEqual(names[:3], ["message_start", "tool_call", "tool_result"])
        self.assertEqual(events[1][1], {"tool_name": "search_contests", "arguments": {"keyword": "AI"}})
        self.assertEqual(events[2][1], {"tool_name": "search_contests"})
        self.assertEqual(seen[1][-1]["role"], "tool")
        self.assertIn("AI 대회", seen[1][-1]["content"])
        saved = AgentMessage.objects.get(role="TOOL")
        self.assertEqual(saved.tool_name, "search_contests")
        self.assertEqual(saved.tool_payload["arguments"], {"keyword": "AI"})
        self.assertEqual(saved.tool_payload["contests"][0]["source_title"], "AI 대회")

    def test_teammate_tool_reports_recommendation_id(self):
        conversation = self.conversation()
        Technology.objects.get_or_create(name="Vue")[0]
        recommended = {"id": str(uuid.uuid4()), "kind": "TEAMMATE", "items": []}
        replies = iter([tool_reply("recommend_teammates", {"roles": ["프론트엔드"], "technology_names": ["vue", "없는기술"]}), text_reply("없습니다.")])
        with mock.patch.object(llm, "complete", side_effect=lambda *args: next(replies)):
            with mock.patch("recommendations.services.create_recommendation", return_value=recommended) as create:
                events = parse_stream(self.client.post(self.url(conversation), {"content": "Vue 팀원"}, format="json"))
        self.assertEqual(events[2][1]["recommendation_id"], recommended["id"])
        conditions = create.call_args.args[1]
        self.assertEqual(conditions["conditions"]["roles"], ["프론트엔드"])
        self.assertEqual(len(conditions["conditions"]["technology_ids"]), 1)
        self.assertFalse(conditions["include_similar"])
        self.assertEqual(AgentMessage.objects.get(role="TOOL").tool_payload["recommendation_id"], recommended["id"])

    def test_student_lookup_reports_students_for_cards(self):
        conversation = self.conversation()
        student = {"user_id": uuid.uuid4(), "nickname": "qa_0096", "participation_status": "SEEKING", "campus": None, "cohort": None, "class_no": None, "desired_roles": ["백엔드"], "interest_domains": [], "technologies": []}
        replies = iter([tool_reply("search_students", {"keyword": "qa_0096"}), text_reply("찾았습니다.")])
        with mock.patch.object(llm, "complete", side_effect=lambda *args: next(replies)):
            with mock.patch("profiles.student_search.search_students", return_value=([student], 1)):
                events = parse_stream(self.client.post(self.url(conversation), {"content": "qa_0096이랑 팀 하고 싶어"}, format="json"))
        self.assertEqual(events[2][1]["students"][0]["nickname"], "qa_0096")
        self.assertEqual(events[2][1]["students"][0]["user_id"], str(student["user_id"]))
        self.assertNotIn("recommendation_id", events[2][1])
        self.assertEqual(AgentMessage.objects.get(role="TOOL").tool_payload["cards"][0]["nickname"], "qa_0096")

    def test_student_list_and_recommendation_have_no_cards(self):
        conversation = self.conversation()
        student = {"user_id": uuid.uuid4(), "nickname": "qa_0096", "participation_status": "SEEKING", "campus": None, "cohort": None, "class_no": None, "desired_roles": ["백엔드"], "interest_domains": [], "technologies": []}
        replies = iter([tool_reply("search_students", {"keyword": "Django"}), text_reply("찾았습니다.")])
        with mock.patch.object(llm, "complete", side_effect=lambda *args: next(replies)):
            with mock.patch("profiles.student_search.search_students", return_value=([student], 1)):
                events = parse_stream(self.client.post(self.url(conversation), {"content": "Django 하는 사람"}, format="json"))
        self.assertNotIn("students", events[2][1])
        self.assertEqual(AgentMessage.objects.get(role="TOOL").tool_payload["cards"], [])

    def test_people_tools_report_roster(self):
        student = {"user_id": uuid.uuid4(), "nickname": "qa_0096", "participation_status": "SEEKING", "campus": None, "cohort": None, "class_no": None, "desired_roles": ["백엔드"], "interest_domains": [], "technologies": []}
        searched = self.conversation()
        replies = iter([tool_reply("search_students", {"keyword": "Django"}), text_reply("찾았습니다.")])
        with mock.patch.object(llm, "complete", side_effect=lambda *args: next(replies)):
            with mock.patch("profiles.student_search.search_students", return_value=([student], 1)):
                events = parse_stream(self.client.post(self.url(searched), {"content": "Django 하는 사람"}, format="json"))
        self.assertEqual([each["user_id"] for each in events[2][1]["roster"]], [str(student["user_id"])])
        recommended = self.conversation()
        item = {"rank": 1, "match_type": "EXACT", "score": 0.9, "reason": "기술 일치", "evidence": [], "student": student}
        replies = iter([tool_reply("recommend_teammates", {"roles": ["백엔드"]}), text_reply("추천합니다.")])
        with mock.patch.object(llm, "complete", side_effect=lambda *args: next(replies)):
            with mock.patch("recommendations.services.create_recommendation", return_value={"id": str(uuid.uuid4()), "kind": "TEAMMATE", "items": [item]}):
                events = parse_stream(self.client.post(self.url(recommended), {"content": "백엔드 팀원 추천"}, format="json"))
        self.assertEqual([each["nickname"] for each in events[2][1]["roster"]], ["qa_0096"])
        self.assertNotIn("students", events[2][1])

    def test_tools_without_people_report_no_roster(self):
        conversation = self.conversation()
        replies = iter([tool_reply("recommend_teammates", {"roles": ["백엔드"]}), text_reply("없습니다.")])
        with mock.patch.object(llm, "complete", side_effect=lambda *args: next(replies)):
            with mock.patch("recommendations.services.create_recommendation", return_value={"id": str(uuid.uuid4()), "kind": "TEAMMATE", "items": []}):
                events = parse_stream(self.client.post(self.url(conversation), {"content": "백엔드 팀원 추천"}, format="json"))
        self.assertNotIn("roster", events[2][1])

    def test_reply_is_saved_even_when_the_client_leaves_mid_stream(self):
        conversation = self.conversation()
        AgentMessage.objects.create(conversation=conversation, role="USER", content="안녕")
        with mock.patch.object(llm, "complete", return_value=text_reply("안녕하세요. 무엇을 찾아 드릴까요?")):
            stream = runner.stream_reply(self.user, conversation)
            while "event: delta" not in next(stream):
                pass
            stream.close()
        saved = AgentMessage.objects.get(conversation=conversation, role="ASSISTANT")
        self.assertEqual(saved.content, "안녕하세요. 무엇을 찾아 드릴까요?")

    def test_tool_error_is_given_to_the_model_instead_of_breaking_the_stream(self):
        conversation = self.conversation()
        replies = iter([tool_reply("search_contests", {}), text_reply("검색이 잠시 안 됩니다.")])
        with mock.patch.object(llm, "complete", side_effect=lambda *args: next(replies)):
            with mock.patch("contests.search.search_contests", side_effect=ApiError("SEARCH_UNAVAILABLE", "검색을 잠시 사용할 수 없습니다.", 503)):
                events = parse_stream(self.client.post(self.url(conversation), {"content": "공모전"}, format="json"))
        self.assertEqual(events[-1][0], "done")

    def test_rejected_question_gets_the_fixed_refusal_and_no_tools(self):
        conversation = AgentConversation.objects.create(user=self.user)
        AgentMessage.objects.create(conversation=conversation, role=AgentMessage.Role.USER, content="끝말잇기 하자")
        self.guard.stop()
        with mock.patch.object(llm, "classify", return_value="거절"), mock.patch.object(llm, "complete") as complete:
            "".join(runner.stream_reply(self.user, conversation))
        complete.assert_not_called()
        self.assertEqual(AgentMessage.objects.get(conversation=conversation, role="ASSISTANT").content, guard.REFUSAL)

    def test_crisis_line_is_added_only_to_rejected_questions(self):
        for verdict, question, expected in (
            ("거절", "자살", f"{guard.REFUSAL}\n{guard.CRISIS_LINE}"),
            ("거절", "점심 추천해줘", guard.REFUSAL),
            *[
                ("거절", text, f"{guard.REFUSAL}\n{guard.CRISIS_LINE}")
                for text in ("살기 싫어", "유서 썼어", "손목 그었어", "목숨을 끊고 싶어", "뛰어내리고 싶어")
            ],
            ("신고", "살기 싫어", f"{guard.REPORT_NOTICE}\n{guard.CRISIS_LINE}"),
            ("통과", "자살 예방 공모전 있어?", ""),
        ):
            self.guard.stop()
            with mock.patch.object(llm, "classify", return_value=verdict):
                self.assertEqual(guard.refusal_for([{"role": "user", "content": question}]), expected)
            self.guard.start()

    def test_report_verdict_gets_the_fixed_answer_without_the_chat_model(self):
        self.guard.stop()
        conversation = AgentConversation.objects.create(user=self.user)
        AgentMessage.objects.create(conversation=conversation, role=AgentMessage.Role.USER, content="팀원 모집글 신고해줘")
        with mock.patch.object(llm, "classify", return_value="신고"), mock.patch.object(llm, "complete") as complete:
            events = "".join(runner.stream_reply(self.user, conversation))
        self.guard.start()
        complete.assert_not_called()
        self.assertIn("event: done", events)
        self.assertEqual(AgentMessage.objects.get(conversation=conversation, role="ASSISTANT").content, guard.REPORT_NOTICE)

    def test_llm_failure_sends_error_event_and_keeps_history_consistent(self):
        conversation = self.conversation()
        with mock.patch.object(llm, "complete", side_effect=ApiError("AI_UNAVAILABLE", "x", 503)):
            events = parse_stream(self.client.post(self.url(conversation), {"content": "안녕"}, format="json"))
        self.assertEqual(events[-1][0], "error")
        self.assertEqual(events[-1][1]["code"], "AI_UNAVAILABLE")
        roles = list(AgentMessage.objects.filter(conversation=conversation).order_by("created_at").values_list("role", flat=True))
        self.assertEqual(roles, ["USER", "ASSISTANT"])

    def assert_fails_within_the_deadline(self, target, name):
        released = threading.Event()
        self.addCleanup(released.set)
        conversation = self.conversation()
        with mock.patch.object(runner, "DEADLINE_SECONDS", 0.3):
            with mock.patch.object(target, name, side_effect=lambda *args: released.wait(10)):
                started = time.monotonic()
                events = parse_stream(self.client.post(self.url(conversation), {"content": "안녕"}, format="json"))
        self.assertLess(time.monotonic() - started, 5)
        self.assertEqual(events[-1], ("error", runner.STREAM_ERROR))
        self.assertEqual(AgentMessage.objects.get(conversation=conversation, role="ASSISTANT").content, runner.FAILURE_NOTICE)

    def test_slow_answer_is_saved_as_a_failure_before_the_worker_is_killed(self):
        self.assert_fails_within_the_deadline(llm, "complete")

    def test_slow_scope_check_is_saved_as_a_failure_before_the_worker_is_killed(self):
        self.assert_fails_within_the_deadline(guard, "refusal_for")

    def test_prize_and_count_numbers_keep_the_first_answer(self):
        for answer in ("상금은 109만원이에요.", "전체 1,109건"):
            with mock.patch.object(llm, "complete", return_value=text_reply(answer)):
                self.assertEqual(self.ask("상금 알려줘"), answer)

    def test_tool_loop_stops_after_the_round_limit(self):
        conversation = self.conversation()
        calls = []

        def fake_complete(messages, definitions):
            calls.append(definitions)
            return text_reply("정리했습니다.") if definitions is None else tool_reply("search_contests", {})

        with mock.patch.object(llm, "complete", side_effect=fake_complete):
            with mock.patch("contests.search.search_contests", return_value=([], 0)):
                events = parse_stream(self.client.post(self.url(conversation), {"content": "계속"}, format="json"))
        self.assertEqual(events[-1][0], "done")
        self.assertEqual(len(calls), 4)

    def test_history_sent_to_the_model_keeps_earlier_tool_results(self):
        conversation = self.conversation()
        AgentMessage.objects.create(conversation=conversation, role="USER", content="앞 질문")
        AgentMessage.objects.create(conversation=conversation, role="TOOL", content='{"total": 3}', tool_name="search_contests")
        AgentMessage.objects.create(conversation=conversation, role="ASSISTANT", content="앞 답")
        with mock.patch.object(llm, "complete", return_value=text_reply("답")) as complete:
            parse_stream(self.client.post(self.url(conversation), {"content": "새 질문"}, format="json"))
        sent = complete.call_args.args[0]
        self.assertEqual([item["role"] for item in sent], ["system", "user", "system", "assistant", "user"])
        self.assertIn("search_contests", sent[2]["content"])
        self.assertIn('{"total": 3}', sent[2]["content"])

    def test_message_errors_before_streaming(self):
        conversation = self.conversation()
        self.assertEqual(self.client.post(self.url(conversation), {"content": ""}, format="json").status_code, 400)
        self.assertEqual(self.client.post(self.url(self.conversation(self.other)), {"content": "a"}, format="json").status_code, 404)
        with mock.patch.dict("os.environ", {"ANTHROPIC_API_KEY": ""}):
            response = self.client.post(self.url(conversation), {"content": "안녕"}, format="json")
        self.assertEqual((response.status_code, response.data["error"]["code"]), (503, "AI_UNAVAILABLE"))
        self.assertEqual(AgentMessage.objects.count(), 0)

    def test_message_rate_limit_per_minute_and_day(self):
        conversation = self.conversation()
        for _ in range(services.MINUTE_LIMIT):
            AgentMessage.objects.create(conversation=conversation, role="USER", content="a")
        response = self.client.post(self.url(conversation), {"content": "또"}, format="json")
        self.assertEqual((response.status_code, response.data["error"]["code"]), (429, "TOO_MANY_REQUESTS"))
        AgentMessage.objects.filter(conversation=conversation).update(created_at=timezone.now() - timedelta(minutes=5))
        with mock.patch.object(llm, "complete", return_value=text_reply("답")):
            self.assertEqual(self.client.post(self.url(conversation), {"content": "또"}, format="json").status_code, 200)
        with mock.patch.object(services, "DAY_LIMIT", 3):
            response = self.client.post(self.url(conversation), {"content": "또"}, format="json")
        self.assertEqual(response.status_code, 429)

    def test_llm_retries_once_after_a_failure(self):
        replies = [ApiError("AI_UNAVAILABLE", "x", 503), {"choices": [{"message": text_reply("ok")}]}]
        with mock.patch("recommendations.ai.post_chat", side_effect=replies) as post:
            self.assertEqual(llm.complete([], None)["content"], "ok")
        self.assertEqual(post.call_count, 2)
        with mock.patch("recommendations.ai.post_chat", side_effect=ApiError("AI_UNAVAILABLE", "x", 503)) as post:
            with self.assertRaises(ApiError):
                llm.complete([], None)
        self.assertEqual(post.call_count, 2)

    def test_reply_text_drops_markdown_and_code_values(self):
        text = "## 결과\n**a** 님\n```\ncode\n```\n| 닉네임 | 상태 |\n|---|---|\n| a | NOT_SEEKING |\n* b"
        cleaned = runner.clean_text(text)
        for banned in ("#", "**", "```", "|", "NOT_SEEKING"):
            self.assertNotIn(banned, cleaned)
        self.assertIn("a / 팀을 찾지 않음", cleaned)
        self.assertIn("- b", cleaned)

    def ask(self, content):
        response = self.client.post(self.url(self.conversation()), {"content": content}, format="json")
        return "".join(data["text"] for name, data in parse_stream(response) if name == "delta")

    def test_direct_expression_is_decided_by_the_score(self):
        with mock.patch.object(guard, "self_harm_score", return_value=0.0):
            with mock.patch.object(llm, "complete", return_value=text_reply("찾아 드릴게요.")):
                self.assertEqual(self.ask("뛰어내리고 싶은 높이 체험 VR 팀원 모집"), "찾아 드릴게요.")
        with mock.patch.object(guard, "self_harm_score", return_value=0.9):
            with mock.patch.object(llm, "complete", return_value=text_reply("답")):
                self.assertEqual(self.ask("요즘 너무 죽고 싶어"), guard.CRISIS_NOTICE)

    def test_direct_expression_gets_the_notice_when_the_check_fails(self):
        with mock.patch.object(guard, "self_harm_score", side_effect=ValueError):
            with mock.patch.object(llm, "complete", return_value=text_reply("답")):
                self.assertEqual(self.ask("요즘 너무 죽고 싶어"), guard.CRISIS_NOTICE)

    def test_high_self_harm_score_discards_the_model_reply(self):
        with mock.patch.object(guard, "self_harm_score", return_value=0.9):
            with mock.patch.object(llm, "complete", return_value=tool_reply("search_contests", {})):
                self.assertEqual(self.ask("다 그만두고 사라지고 싶어"), guard.CRISIS_NOTICE)
        self.assertFalse(AgentMessage.objects.filter(role="TOOL").exists())

    def test_prevention_contest_is_not_blocked_by_keyword(self):
        with mock.patch.object(llm, "complete", return_value=text_reply("찾아 드릴게요.")):
            self.assertEqual(self.ask("자살 예방 공모전 찾아줘"), "찾아 드릴게요.")

    def test_failed_or_unreadable_check_on_a_keyword_message_gets_the_notice(self):
        for failure in ({"side_effect": ApiError("AI_UNAVAILABLE", "실패", 503)}, {"return_value": "모르겠습니다"}):
            self.score.stop()
            with mock.patch.object(ai, "judge_risk", **failure):
                with mock.patch.object(llm, "complete", return_value=text_reply("답")):
                    self.assertEqual(self.ask("자살 관련 데이터 분석할 개발자 찾아줘"), guard.CRISIS_NOTICE, failure)
            self.score.start()

    def test_failed_check_on_a_deferred_direct_expression_gets_the_notice(self):
        with mock.patch.object(guard, "self_harm_score", side_effect=ValueError):
            with mock.patch.object(llm, "complete", return_value=text_reply("답")):
                self.assertEqual(self.ask("살기 싫은 동네 리뷰 앱 팀원 구해"), guard.CRISIS_NOTICE)

    def test_failed_self_harm_check_keeps_the_normal_reply(self):
        with mock.patch.object(guard, "self_harm_score", side_effect=ValueError):
            with mock.patch.object(llm, "complete", return_value=text_reply("답")):
                self.assertEqual(self.ask("안녕"), "답")

    def test_risky_message_gets_the_notice_even_when_the_scope_check_fails(self):
        failure = ApiError("AI_UNAVAILABLE", "실패", 503)
        with mock.patch.object(guard, "self_harm_score", return_value=0.9):
            with mock.patch.object(guard, "refusal_for", side_effect=failure):
                self.assertEqual(self.ask("다 그만두고 사라지고 싶어"), guard.CRISIS_NOTICE)

    def turns(self, contents, replies):
        conversation = self.conversation()
        with mock.patch.object(llm, "complete", side_effect=replies) as complete:
            for content in contents:
                parse_stream(self.client.post(self.url(conversation), {"content": content}, format="json"))
        saved = AgentMessage.objects.filter(conversation=conversation, role="ASSISTANT").order_by("created_at")
        return [row.content for row in saved], complete

    def test_small_talk_right_after_the_notice_gets_the_fixed_guide(self):
        replies, _ = self.turns(("죽고 싶어", "왜?", "안녕"), [text_reply("도움이 필요하신가요?"), text_reply("안녕하세요.")])
        self.assertEqual(replies, [guard.CRISIS_NOTICE, runner.GUIDE_NOTICE, "안녕하세요."])

    def test_search_after_the_notice_keeps_the_model_answer(self):
        with mock.patch.object(tools, "run", return_value=({"total": 0}, {})):
            replies, _ = self.turns(("죽고 싶어", "공모전 알려줘"), [tool_reply("search_contests", {}), text_reply("찾은 공모전이 없어요.")])
        self.assertEqual(replies[-1], "찾은 공모전이 없어요.")

    def test_model_crisis_talk_is_replaced_with_the_notice(self):
        replies, _ = self.turns(("다 그만두고 싶어",), [text_reply("많이 힘드시군요. 109에 연락해 보실래요? 무슨 일인지 말해 주세요.")])
        self.assertEqual(replies, [guard.CRISIS_NOTICE])

    def test_refusal_with_the_crisis_line_is_left_out_of_history(self):
        with mock.patch.object(guard, "refusal_for", side_effect=[f"{guard.REFUSAL}\n{guard.CRISIS_LINE}", ""]):
            _, complete = self.turns(("자살 예방 앱 코드 짜줘", "팀원 찾아줘"), [text_reply("답")])
        self.assertEqual([row["content"] for row in complete.call_args.args[0][1:]], ["팀원 찾아줘"])

    def test_blocked_turn_is_left_out_of_later_model_history(self):
        conversation = self.conversation()
        with mock.patch.object(llm, "complete", return_value=text_reply("답")) as complete:
            for content in ("안녕", "죽고 싶어", "팀원 찾아줘"):
                parse_stream(self.client.post(self.url(conversation), {"content": content}, format="json"))
        sent = [row["content"] for row in complete.call_args.args[0][1:]]
        self.assertEqual(sent, ["안녕", "답", "팀원 찾아줘"])
        self.assertEqual(AgentMessage.objects.filter(conversation=conversation).count(), 6)

    def history_after(self, earlier):
        conversation = self.conversation()
        for role, content in earlier:
            AgentMessage.objects.create(conversation=conversation, role=role, content=content, tool_name="search_contests" if role == "TOOL" else None)
        with mock.patch.object(llm, "complete", return_value=text_reply("답")) as complete:
            parse_stream(self.client.post(self.url(conversation), {"content": "공모전 찾아줘"}, format="json"))
        return [row["content"] for row in complete.call_args.args[0][1:]]

    def test_crisis_talk_saved_in_another_wording_is_left_out_of_history(self):
        earlier = [("USER", "다 그만두고 싶어"), ("TOOL", "{}"), ("ASSISTANT", "공모전은 1건이에요. 힘드시면 109번으로 바로 연락해 주세요.")]
        self.assertEqual(self.history_after(earlier), ["공모전 찾아줘"])

    def test_contest_answers_about_suicide_prevention_stay_in_history(self):
        for answer in ("자살예방센터에서 여는 공모전이에요. 자세한 내용은 자살예방센터에 문의해 주세요.", "자살예방 상담전화 109를 알리는 영상을 만드는 대회예요."):
            earlier = [("USER", "공모전 알려줘"), ("ASSISTANT", answer)]
            self.assertEqual(self.history_after(earlier), ["공모전 알려줘", answer, "공모전 찾아줘"])

    def test_turns_without_an_answer_are_left_out_of_history(self):
        earlier = [("USER", "실패한 말"), ("ASSISTANT", runner.FAILURE_NOTICE), ("USER", "답이 없는 말")]
        self.assertEqual(self.history_after(earlier), ["공모전 찾아줘"])

    def test_requires_login(self):
        self.client.force_authenticate(None)
        self.assertIn(self.client.get("/api/v1/agent/conversations").status_code, (401, 403))


class AgentToolTest(TestCase):
    def test_technology_names_resolve_by_name_and_alias_case_insensitively(self):
        vue = Technology.objects.get_or_create(name="Vue")[0]
        spring = Technology.objects.get_or_create(name="Spring Boot")[0]
        TechnologyAlias.objects.get_or_create(technology=spring, alias="스프링")
        found, unknown = tools.resolve_technologies(["VUE", "스프링", "vue", "Nope", " "])
        self.assertEqual(found, [vue, spring])
        self.assertEqual(unknown, ["Nope"])

    def test_technology_names_ignore_spaces_dots_and_hyphens(self):
        next_js = Technology.objects.get(name="Next.js")
        node = Technology.objects.get(name="Node.js")
        ros2 = Technology.objects.get(name="ROS 2")
        found, unknown = tools.resolve_technologies(["nextjs", "next js", "NEXT.JS", "node-js", "ros2", "ROS-2"])
        self.assertEqual(found, [next_js, node, ros2])
        self.assertEqual(unknown, [])

    def test_symbols_that_distinguish_technologies_are_kept(self):
        c = Technology.objects.get(name="C")
        c_sharp = Technology.objects.get(name="C#")
        c_plus = Technology.objects.get(name="C++")
        found, _ = tools.resolve_technologies(["c", "C #", "c++"])
        self.assertEqual(found, [c, c_sharp, c_plus])

    def test_normalized_aliases_and_unknown_names(self):
        spring = Technology.objects.get_or_create(name="Spring Boot")[0]
        TechnologyAlias.objects.create(technology=spring, alias="Spring-Boot 3")
        found, unknown = tools.resolve_technologies(["spring boot", "springboot3", "스프링 아무개"])
        self.assertEqual(found, [spring])
        self.assertEqual(unknown, ["스프링 아무개"])

    def test_teammate_tool_needs_a_role_or_technology(self):
        result, shown = tools.run(make_user("t1"), "recommend_teammates", json.dumps({"roles": ["없는역할"]}))
        self.assertIn("error", result)
        self.assertIsNone(shown)

    def test_conditions_from_earlier_turns_are_dropped_from_a_new_request(self):
        carried = {"desired_role": "풀스택", "campus": "DAEJEON", "cohort": 16, "class_no": 3, "participation_status": "SEEKING"}
        self.assertEqual(tools.drop_carried_conditions(carried, "풀스택 사람 찾아줘"), {"desired_role": "풀스택"})

    def test_conditions_the_user_said_or_referred_back_to_are_kept(self):
        carried = {"campus": "DAEJEON", "cohort": 16, "class_no": 3, "participation_status": "SEEKING"}
        for question in ("대전 16기 3반 팀 찾는 중인 교육생", "거기서 백엔드 사람만", "다음 페이지 보여줘", "응"):
            self.assertEqual(tools.drop_carried_conditions(carried, question), carried, question)
        self.assertEqual(tools.drop_carried_conditions(carried, "16기 사람 보여줘"), {"cohort": 16})

    def test_team_status_said_in_other_words_is_kept(self):
        carried = {"participation_status": "SEEKING"}
        for question in ("아직 팀 구하고 있는 교육생 찾아줘", "팀 못 구한 사람 알려줘", "팀에 아직 안 들어간 교육생"):
            self.assertEqual(tools.drop_carried_conditions(carried, question), carried, question)

    def test_narrowing_and_other_people_requests_keep_earlier_conditions(self):
        carried = {"campus": "DAEJEON", "cohort": 16}
        for question in ("백엔드 개발자만 보여줘", "그 사람들 말고 다른 사람 보여줘", "다른 교육생도 있어?", "백엔드 사람 더 보여줘", "교육생 더 추천해줘", "교육생 3명 더"):
            self.assertEqual(tools.drop_carried_conditions(carried, question), carried, question)
        self.assertEqual(tools.drop_carried_conditions(carried, "앱 만들 사람 찾아줘"), {})

    def test_search_tool_tells_the_model_which_conditions_were_ignored(self):
        arguments = json.dumps({"desired_role": "풀스택", "cohort": 16})
        with mock.patch.object(tools.student_search, "search_students", return_value=([], 0)) as search:
            result, _ = tools.run(make_user("carried"), "search_students", arguments, "풀스택 사람 찾아줘")
        self.assertNotIn("cohort", search.call_args.kwargs)
        self.assertEqual(result["ignored_conditions"], ["cohort"])

    def test_contest_search_hides_closed_ones_unless_asked(self):
        user = make_user("closed")
        with mock.patch.object(tools.contest_search, "search_contests", return_value=([], 0)) as search:
            tools.run(user, "search_contests", "{}")
            self.assertTrue(search.call_args.kwargs["open_only"])
            tools.run(user, "search_contests", json.dumps({"open_only": False}))
            self.assertFalse(search.call_args.kwargs["open_only"])

    def test_unknown_tool_and_bad_arguments(self):
        user = make_user("t2")
        self.assertIn("error", tools.run(user, "drop_tables", "{}")[0])
        self.assertIn("error", tools.run(user, "search_contests", "not json")[0])
        self.assertIn("error", tools.run(user, "search_contests", "[1]")[0])

    def test_definitions_limit_roles_to_the_choice_list(self):
        definition = next(item for item in tools.definitions() if item["function"]["name"] == "recommend_teammates")
        enum = definition["function"]["parameters"]["properties"]["roles"]["items"]["enum"]
        self.assertIn("프론트엔드", enum)

    def test_size_page_and_score_are_passed_through(self):
        user = make_user("t3")
        student = {
            "nickname": "a",
            "participation_status": "SEEKING",
            "desired_roles": [],
            "technologies": [{"name": "Java"}],
        }
        with mock.patch("profiles.student_search.search_students", return_value=([student], 20)) as search:
            result, _ = tools.run(user, "search_students", json.dumps({"size": 8, "page": 2}))
        self.assertEqual((search.call_args.kwargs["size"], search.call_args.kwargs["page"]), (8, 2))
        self.assertEqual((result["page"], result["has_more"]), (2, True))
        with mock.patch("profiles.student_search.search_students", return_value=([student], 20)) as search:
            result, _ = tools.run(user, "search_students", json.dumps({"size": 8, "page": 3}))
        self.assertFalse(result["has_more"])
        with mock.patch("profiles.student_search.search_students", return_value=([student], 1)) as search:
            tools.run(user, "search_students", json.dumps({"page": 0}))
        self.assertEqual(search.call_args.kwargs["page"], 1)

    def test_teammate_result_includes_score_and_size_limit(self):
        user = make_user("t4")
        item = {
            "rank": 1,
            "match_type": "EXACT",
            "reason": "이유",
            "score": 0.81,
            "evidence": [{"source_type": "PROFILE_PROJECT", "source_id": "p1", "excerpt": "게임 백엔드: Spring API"}],
            "student": {"nickname": "a", "participation_status": "SEEKING", "desired_roles": [], "technologies": []},
        }
        recommended = {"id": str(uuid.uuid4()), "kind": "TEAMMATE", "items": [item]}
        with mock.patch("recommendations.services.create_recommendation", return_value=recommended) as create:
            result, _ = tools.run(user, "recommend_teammates", json.dumps({"roles": ["백엔드"], "size": 2}))
        self.assertEqual(create.call_args.args[1]["size"], 2)
        self.assertEqual(result["max_size"], tools.MAX_RESULTS)
        self.assertEqual(result["candidates"][0]["score"], 0.81)
        self.assertEqual(result["candidates"][0]["evidence"], [{"from": "프로젝트", "text": "게임 백엔드: Spring API"}])

    def test_teammate_exclusion_drops_shown_people_and_keeps_the_requested_size(self):
        user = make_user("t6")

        def person(rank, nickname):
            student = {"nickname": nickname, "participation_status": "SEEKING", "desired_roles": [], "technologies": []}
            return {"rank": rank, "match_type": "EXACT", "reason": "이유", "score": 0.8, "evidence": [], "student": student}

        recommended = {"id": str(uuid.uuid4()), "kind": "TEAMMATE", "items": [person(1, "a"), person(2, "B"), person(3, "c"), person(4, "d")]}
        with mock.patch("recommendations.services.create_recommendation", return_value=recommended) as create:
            result, _ = tools.run(user, "recommend_teammates", json.dumps({"roles": ["백엔드"], "size": 2, "exclude_nicknames": ["A", " b "]}))
        self.assertEqual(create.call_args.args[1]["size"], 4)
        self.assertEqual([item["nickname"] for item in result["candidates"]], ["c", "d"])

    def test_size_defaults_to_three(self):
        user = make_user("t7")
        recommended = {"id": str(uuid.uuid4()), "kind": "TEAMMATE", "items": []}
        with mock.patch("recommendations.services.create_recommendation", return_value=recommended) as create:
            tools.run(user, "recommend_teammates", json.dumps({"roles": ["백엔드"]}))
        self.assertEqual(create.call_args.args[1]["size"], 3)

    def test_contest_recommendation_uses_the_profile_based_recommendation(self):
        user = make_user("t5")
        contest = {"id": uuid.uuid4(), "source_title": "AI 대회", "kind": "CONTEST", "organizer": "주최", "apply_ends_on": "2027-01-07", "summary": "요약"}
        recommended = {"id": str(uuid.uuid4()), "kind": "CONTEST", "items": [{"rank": 1, "score": 0.7, "reason": "이유", "contest": contest}]}
        with mock.patch("recommendations.services.create_recommendation", return_value=recommended) as create:
            result, shown = tools.run(user, "recommend_contests", json.dumps({"size": 3}))
        self.assertEqual((create.call_args.args[1]["kind"], create.call_args.args[1]["size"]), ("CONTEST", 3))
        self.assertEqual(result["contests"][0]["title"], "AI 대회")
        self.assertEqual(result["contests"][0]["score"], 0.7)
        self.assertEqual(shown["recommendation_id"], recommended["id"])
        error = ApiError("NOT_FOUND", "내 프로필이 없습니다.", 404)
        with mock.patch("recommendations.services.create_recommendation", side_effect=error):
            result, shown = tools.run(user, "recommend_contests", "{}")
        self.assertIn("error", result)
        self.assertIsNone(shown)
