import os

from django.http import StreamingHttpResponse

from agent import runner, selectors
from agent.models import AgentConversation, AgentMessage
from common.exceptions import ApiError


def create_conversation(user, title):
    return AgentConversation.objects.create(user=user, title=title)


def delete_conversation(user, conversation_id):
    selectors.get_conversation(user, conversation_id).delete()


def send_message(user, conversation_id, content):
    conversation = selectors.get_conversation(user, conversation_id)
    if not os.environ.get("LLM_API_KEY"):
        raise ApiError("AI_UNAVAILABLE", "Agent를 잠시 사용할 수 없습니다.", 503)
    AgentMessage.objects.create(conversation=conversation, role=AgentMessage.Role.USER, content=content)
    response = StreamingHttpResponse(runner.stream_reply(user, conversation), content_type="text/event-stream")
    response["Cache-Control"] = "no-cache"
    response["X-Accel-Buffering"] = "no"
    return response
