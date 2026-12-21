from rest_framework import serializers

MAX_PAGE_SIZE = 100
MAX_MESSAGE_LENGTH = 2000


class ConversationCreateSerializer(serializers.Serializer):
    title = serializers.CharField(min_length=1, max_length=100)


class ConversationQuerySerializer(serializers.Serializer):
    page = serializers.IntegerField(required=False, min_value=1, default=1)
    size = serializers.IntegerField(required=False, min_value=1, max_value=MAX_PAGE_SIZE, default=20)


class MessageQuerySerializer(serializers.Serializer):
    size = serializers.IntegerField(required=False, min_value=1, max_value=MAX_PAGE_SIZE, default=50)
    before = serializers.UUIDField(required=False)


class MessageCreateSerializer(serializers.Serializer):
    content = serializers.CharField(min_length=1, max_length=MAX_MESSAGE_LENGTH)


def conversation_data(conversation):
    return {"id": str(conversation.id), "title": conversation.title, "updated_at": conversation.updated_at}


def message_data(message):
    return {
        "id": str(message.id),
        "role": message.role,
        "content": message.content,
        "tool_name": message.tool_name,
        "tool_payload": message.tool_payload,
        "created_at": message.created_at,
    }
