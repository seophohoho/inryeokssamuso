from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from common.exceptions import ApiError
from common.responses import success
from github_data import selectors, services
from github_data.serializers import GithubLinkSerializer


class MyGithubView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        detail = selectors.get_link_detail(request.user.pk)
        if detail is None:
            raise ApiError("NOT_FOUND", "연동한 GitHub 계정이 없습니다.", 404)
        return success(detail)

    def put(self, request):
        serializer = GithubLinkSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if not serializer.validated_data["consent"]:
            raise ApiError("CONSENT_REQUIRED", "수집 동의가 필요합니다.", 400)
        services.connect(request.user, serializer.validated_data["login"])
        return success(selectors.get_link_detail(request.user.pk))

    def delete(self, request):
        services.disconnect(request.user)
        return success(None)
