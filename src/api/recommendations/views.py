import time

from rest_framework.views import APIView

from common.responses import success
from recommendations import ai, services
from recommendations.serializers import RecommendationInputSerializer

DEADLINE_SECONDS = 25


class RecommendationListView(APIView):
    def post(self, request):
        serializer = RecommendationInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        with ai.deadline(time.monotonic() + DEADLINE_SECONDS):
            data = services.create_recommendation(request.user, serializer.validated_data)
        return success(data, status=201)


class RecommendationDetailView(APIView):
    def get(self, request, recommendation_id):
        return success(services.get_recommendation(request.user, recommendation_id))
