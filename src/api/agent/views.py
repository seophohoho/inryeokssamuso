from rest_framework.views import APIView

from agent import selectors, services
from agent.serializers import (
    ConversationCreateSerializer,
    ConversationQuerySerializer,
    MessageCreateSerializer,
    MessageQuerySerializer,
    conversation_data,
    message_data,
)
from common.responses import success


class ConversationListView(APIView):
    def get(self, request):
        serializer = ConversationQuerySerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        params = serializer.validated_data
        rows, total = selectors.list_conversations(request.user, params["page"], params["size"])
        meta = {"page": params["page"], "size": params["size"], "total": total}
        return success({"items": [conversation_data(row) for row in rows]}, meta=meta)

    def post(self, request):
        serializer = ConversationCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        conversation = services.create_conversation(request.user, serializer.validated_data["title"])
        return success(conversation_data(conversation), status=201)


class ConversationDetailView(APIView):
    def delete(self, request, conversation_id):
        services.delete_conversation(request.user, conversation_id)
        return success(None)


class MessageListView(APIView):
    def get(self, request, conversation_id):
        serializer = MessageQuerySerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        params = serializer.validated_data
        conversation = selectors.get_conversation(request.user, conversation_id)
        rows, next_cursor = selectors.list_messages(conversation, params["size"], params.get("before"))
        return success({"items": [message_data(row) for row in rows]}, meta={"next_cursor": next_cursor})

    def post(self, request, conversation_id):
        serializer = MessageCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return services.send_message(request.user, conversation_id, serializer.validated_data["content"])
