from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from common.exceptions import ApiError
from common.responses import success
from profiles import selectors, services
from profiles.serializers import AffiliationSerializer, OnboardingSerializer


class MyProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        detail = selectors.get_profile_detail(request.user.pk)
        if detail is None:
            raise ApiError("NOT_FOUND", "프로필이 없습니다.", 404)
        return success(detail)

    def patch(self, request):
        serializer = AffiliationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return success(services.update_affiliation(request.user.pk, serializer.validated_data))


class MyOnboardingView(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request):
        serializer = OnboardingSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return success(services.complete_onboarding(request.user, serializer.validated_data))
