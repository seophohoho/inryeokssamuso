from django.utils import timezone
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from common.exceptions import ApiError
from common.responses import success
from metaverse import selectors, services
from metaverse.serializers import (
    CharacterSerializer,
    DrinkOrderSerializer,
    ItemPurchaseSerializer,
    OnboardingCompletionSerializer,
    StudyEndSerializer,
    character_data,
)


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


class MyDrinkOrdersView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = DrinkOrderSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return success(services.order_drink(request.user.pk, serializer.validated_data["drink_key"]), status=201)


class MyStudySessionsView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        session = services.start_study(request.user.pk)
        started_at = timezone.localtime(session.started_at).isoformat()
        return success({"id": str(session.pk), "started_at": started_at}, status=201)


class MyStudySessionView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, session_id):
        serializer = StudyEndSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return success(services.end_study(request.user.pk, session_id))
