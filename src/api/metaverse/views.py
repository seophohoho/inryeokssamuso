from datetime import UTC

from django.utils import timezone
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from common.exceptions import ApiError
from common.internal import InternalAPIView
from common.responses import success
from metaverse import selectors, services
from metaverse.serializers import (
    ActivePetSerializer,
    CharacterSerializer,
    ChatMessageCreateSerializer,
    ChatMessageQuerySerializer,
    DrinkOrderSerializer,
    GachaPullSerializer,
    ItemPurchaseSerializer,
    OnboardingCompletionSerializer,
    PetRenameSerializer,
    PopularityVoteSerializer,
    PositionsSaveSerializer,
    StudyEndSerializer,
    StudyStartSerializer,
    character_data,
    chat_message_data,
    gacha_pull_data,
)
from profiles import services as profile_services


class MyCharacterView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        character = selectors.get_character(request.user.pk)
        if character is None:
            raise ApiError("NOT_FOUND", "캐릭터가 없습니다.", 404)
        return success(character_data(character))

    def put(self, request):
        serializer = CharacterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        character = services.save_character(request.user.pk, **serializer.validated_data)
        return success(character_data(character))


class MyPendingGuideView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, guide_key):
        services.finish_guide(request.user.pk, guide_key)
        return success(None)


class MyOnboardingCompletionView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = OnboardingCompletionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        character = services.finish_onboarding(request.user, **serializer.validated_data)
        return success(character_data(character))


class MyItemsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return success(selectors.get_my_items(request.user.pk))

    def post(self, request):
        serializer = ItemPurchaseSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return success(services.buy_item(request.user.pk, serializer.validated_data["item_key"]), status=201)


class MyPetsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return success(selectors.get_my_pets(request.user.pk))


class MyPetView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, pet_key):
        serializer = PetRenameSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return success(services.rename_pet(request.user.pk, pet_key, serializer.validated_data["nickname"]))


class MyActivePetView(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request):
        serializer = ActivePetSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return success(services.save_active_pet(request.user.pk, serializer.validated_data["pet_key"]))


class MyDrinkOrdersView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = DrinkOrderSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return success(services.order_drink(request.user.pk, **serializer.validated_data), status=201)


class MyActiveDrinkView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return success(selectors.get_active_drink(request.user.pk))


class MyGachaView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return success(selectors.get_my_gacha(request.user.pk))


class MyGachaPullsView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = GachaPullSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        result = services.pull_gacha(request.user.pk, data["id"], data["draw_count"], data["paid_with"])
        return success(gacha_pull_data(result), status=201)


class RealtimeTicketView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        return success(services.issue_ticket(request.user), status=201)


class ChatMessagesView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        serializer = ChatMessageQuerySerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        messages, last = selectors.get_chat_messages(**serializer.validated_data)
        cursor = last and last.astimezone(UTC).isoformat().replace("+00:00", "Z")
        return success({"items": [chat_message_data(m) for m in messages]}, meta={"next_cursor": cursor})


class InternalChatMessagesView(InternalAPIView):
    def post(self, request):
        serializer = ChatMessageCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        message = services.save_chat_message(**serializer.validated_data)
        return success({"id": str(message.pk)}, status=201)


class InternalStudySessionsView(InternalAPIView):
    def post(self, request):
        serializer = StudyStartSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        session = services.start_study_for(serializer.validated_data["user_id"])
        started_at = timezone.localtime(session.started_at).isoformat()
        return success({"id": str(session.pk), "started_at": started_at}, status=201)


class InternalStudySessionView(InternalAPIView):
    def patch(self, request, session_id):
        serializer = StudyEndSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return success(services.end_study_session(session_id))


class InternalPopularityVotesView(InternalAPIView):
    def post(self, request):
        serializer = PopularityVoteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return success(profile_services.vote_popularity(**serializer.validated_data), status=201)


class InternalPositionsView(InternalAPIView):
    def put(self, request):
        serializer = PositionsSaveSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return success(services.save_positions(serializer.validated_data["positions"]))


class InternalCharacterView(InternalAPIView):
    def get(self, request, user_id):
        character = selectors.get_character(user_id)
        if character is None:
            raise ApiError("NOT_FOUND", "캐릭터가 없습니다.", 404)
        return success(
            {
                **character_data(character),
                "nickname": character.user.shown_nickname,
                "active_drink": selectors.get_active_drink(user_id),
                "pet": selectors.get_active_pet(user_id),
            }
        )
