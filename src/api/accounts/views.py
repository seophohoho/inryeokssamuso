from django.middleware.csrf import get_token
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.views import APIView

from accounts import selectors, services
from accounts.cookies import REFRESH_COOKIE, clear_auth_cookies, set_auth_cookies
from accounts.csrf import CsrfProtected
from accounts.serializers import (
    AccountCreateSerializer,
    CodeRequestSerializer,
    NicknameSerializer,
    PasswordResetSerializer,
    SessionCreateSerializer,
    WithdrawalSerializer,
)
from common.exceptions import ApiError
from common.responses import failure, success


class PublicView(APIView):
    authentication_classes: list = []
    permission_classes = [AllowAny, CsrfProtected]


def _user_summary(user):
    return {"user_id": str(user.pk), "login_id": user.login_id, "nickname": user.nickname}


class CsrfTokenView(APIView):
    authentication_classes: list = []
    permission_classes = [AllowAny]

    def get(self, request):
        return success({"csrf_token": get_token(request._request)})


class SignupCodeView(PublicView):
    def post(self, request):
        serializer = CodeRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        issued = services.request_signup_code(serializer.validated_data["mattermost_username"])
        return success(issued, status=201)


class AccountView(PublicView):
    def post(self, request):
        serializer = AccountCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        user, session = services.sign_up(
            username=data["mattermost_username"],
            code=data["code"],
            login_id=data["login_id"],
            password=data["password"],
            affiliation={field: data[field] for field in ("campus", "cohort", "class_no") if field in data},
        )
        return set_auth_cookies(success(_user_summary(user), status=201), session)


class SessionView(PublicView):
    def post(self, request):
        serializer = SessionCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user, session = services.log_in(**serializer.validated_data)
        return set_auth_cookies(success(_user_summary(user)), session)


class CurrentSessionView(PublicView):
    def delete(self, request):
        services.log_out(request.COOKIES.get(REFRESH_COOKIE))
        return clear_auth_cookies(success(None))


class TokenView(PublicView):
    def post(self, request):
        try:
            session = services.rotate_refresh_token(request.COOKIES.get(REFRESH_COOKIE))
        except ApiError as error:
            return clear_auth_cookies(failure(error.error_code, error.message, error.status_code))
        return set_auth_cookies(success(None), session)


class PasswordResetCodeView(PublicView):
    def post(self, request):
        serializer = CodeRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        issued = services.request_password_reset_code(serializer.validated_data["mattermost_username"])
        return success(issued, status=201)


class PasswordResetView(PublicView):
    def post(self, request):
        serializer = PasswordResetSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        services.reset_password(
            username=data["mattermost_username"], code=data["code"], new_password=data["new_password"]
        )
        return success(None)


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return success(selectors.get_me(request.user))

    def delete(self, request):
        serializer = WithdrawalSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        services.withdraw(request.user, serializer.validated_data["password"])
        return clear_auth_cookies(success(None))


class NicknameAvailabilityView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        serializer = NicknameSerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        nickname = serializer.validated_data["nickname"]
        return success({"available": not selectors.exists_other_user_with_nickname(nickname, request.user.pk)})
