from agent.models import AgentConversation, AgentMessage
from common.exceptions import ApiError

NOT_FOUND = "대화가 없습니다."


def list_conversations(user, page, size):
    queryset = AgentConversation.objects.filter(user=user).order_by("-updated_at", "-id")
    return list(queryset[(page - 1) * size : page * size]), queryset.count()


def get_conversation(user, conversation_id):
    conversation = AgentConversation.objects.filter(user=user, id=conversation_id).first()
    if conversation is None:
        raise ApiError("NOT_FOUND", NOT_FOUND, 404)
    return conversation


def list_messages(conversation, size, before_id=None):
    queryset = AgentMessage.objects.filter(conversation=conversation)
    if before_id is not None:
        anchor = queryset.filter(id=before_id).first()
        if anchor is None:
            raise ApiError("VALIDATION_ERROR", "입력값을 확인해 주세요.", 400)
        queryset = queryset.filter(created_at__lt=anchor.created_at) | queryset.filter(
            created_at=anchor.created_at, id__lt=anchor.id
        )
    rows = list(queryset.order_by("-created_at", "-id")[: size + 1])
    next_cursor = str(rows[size - 1].id) if len(rows) > size else None
    return rows[:size], next_cursor


def recent_messages(conversation, limit):
    rows = AgentMessage.objects.filter(conversation=conversation).order_by("-created_at", "-id")[:limit]
    return list(reversed(list(rows)))
