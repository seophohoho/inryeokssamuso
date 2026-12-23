from datetime import timedelta

from django.utils import timezone

from django.http import StreamingHttpResponse

from agent import runner, selectors
from agent.models import AgentConversation, AgentMessage
from common.exceptions import ApiError
from recommendations import ai


def create_conversation(user, title):
    return AgentConversation.objects.create(user=user, title=title)


def delete_conversation(user, conversation_id):
    selectors.get_conversation(user, conversation_id).delete()


MINUTE_LIMIT = 10
DAY_LIMIT = 200


def _check_rate_limit(user):
    now = timezone.now()
    sent = AgentMessage.objects.filter(conversation__user=user, role=AgentMessage.Role.USER)
    if sent.filter(created_at__gte=now - timedelta(minutes=1)).count() >= MINUTE_LIMIT:
        raise ApiError("TOO_MANY_REQUESTS", "메시지를 너무 빨리 보내고 있어요. 잠시 후 다시 시도해 주세요.", 429)
    if sent.filter(created_at__gte=now - timedelta(days=1)).count() >= DAY_LIMIT:
        raise ApiError("TOO_MANY_REQUESTS", "오늘 보낼 수 있는 메시지를 모두 사용했어요. 내일 다시 이용해 주세요.", 429)


def send_message(user, conversation_id, content):
    conversation = selectors.get_conversation(user, conversation_id)
    if not ai.chat_key():
        raise ApiError("AI_UNAVAILABLE", "Agent를 잠시 사용할 수 없습니다.", 503)
    _check_rate_limit(user)
    AgentMessage.objects.create(conversation=conversation, role=AgentMessage.Role.USER, content=content)
    response = StreamingHttpResponse(runner.stream_reply(user, conversation), content_type="text/event-stream")
    response["Cache-Control"] = "no-cache"
    response["X-Accel-Buffering"] = "no"
    return response
