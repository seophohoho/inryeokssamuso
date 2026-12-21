from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from common.exceptions import ApiError
from common.responses import success
from github_data import selectors, services
from github_data.serializers import GithubCallbackSerializer


class MyGithubView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        detail = selectors.get_link_detail(request.user.pk)
        if detail is None:
            raise ApiError("NOT_FOUND", "연동한 GitHub 계정이 없습니다.", 404)
        return success(detail)

    def delete(self, request):
        services.disconnect(request.user)
        return success(None)


class MyGithubOAuthStartView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        return success({"authorize_url": services.start_authorization(request.user)})


class MyGithubOAuthCallbackView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = GithubCallbackSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        services.authorize(request.user, **serializer.validated_data)
        return success(selectors.get_authorization(request.user.pk))


class MyGithubAuthorizationView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        detail = selectors.get_authorization(request.user.pk)
        if detail is None:
            raise ApiError("NOT_FOUND", "대기 중인 GitHub 인증이 없습니다.", 404)
        return success(detail)
