from django.middleware.csrf import get_token
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts import selectors, services
from accounts.cookies import REFRESH_COOKIE, clear_auth_cookies, set_auth_cookies
from accounts.csrf import CsrfProtected
from accounts.serializers import (
    AccountCreateSerializer,
    MattermostSlashCommandSerializer,
    NicknameSerializer,
    PasswordResetSerializer,
    SessionCreateSerializer,
    VerificationStatusRequestSerializer,
    WithdrawalSerializer,
)
from activity import services as activity_services
from activity.client_mode import client_mode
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
        issued = services.request_signup_code()
        return success(issued, status=201)


class VerificationStatusView(PublicView):
    def post(self, request):
        serializer = VerificationStatusRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        status = services.get_verification_status(serializer.validated_data["verification_token"])
        return success(status)


class MattermostSlashCommandView(APIView):
    authentication_classes: list = []
    permission_classes = [AllowAny]
    parser_classes = [FormParser, MultiPartParser, JSONParser]

    def post(self, request):
        services.verify_slash_token(request.data.get("token"))
        serializer = MattermostSlashCommandSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        message = services.verify_slash_command(
            mattermost_user_id=data["user_id"],
            mattermost_username=data["user_name"],
            text=data["text"],
        )
        return Response({"response_type": "ephemeral", "text": message})


class AccountView(PublicView):
    def post(self, request):
        serializer = AccountCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        user, session = services.sign_up(
            verification_token=data["verification_token"],
            login_id=data["login_id"],
            password=data["password"],
            affiliation={field: data[field] for field in ("campus", "cohort", "class_no") if field in data},
            photo=data.get("photo"),
        )
        return set_auth_cookies(success(_user_summary(user), status=201), session)


class SessionView(PublicView):
    def post(self, request):
        serializer = SessionCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user, session = services.log_in(**serializer.validated_data)
        activity_services.record_login(user.pk, client_mode(request))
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
            response = failure(error.error_code, error.message, error.status_code)
            return response if error.error_code == "SESSION_REPLACED" else clear_auth_cookies(response)
        return set_auth_cookies(success(None), session)


class PasswordResetCodeView(PublicView):
    def post(self, request):
        issued = services.request_password_reset_code()
        return success(issued, status=201)


class PasswordResetView(PublicView):
    def post(self, request):
        serializer = PasswordResetSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        services.reset_password(
            verification_token=data["verification_token"],
            new_password=data["new_password"],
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


class MyNicknameView(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request):
        serializer = NicknameSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = services.use_nickname_change(request.user.pk, serializer.validated_data["nickname"])
        return success(
            {"nickname": user.nickname, "nickname_changes_left": selectors.get_nickname_changes_left(user)}
        )


class NicknameAvailabilityView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        serializer = NicknameSerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        nickname = serializer.validated_data["nickname"]
        return success({"available": selectors.is_nickname_available(nickname, request.user.pk)})
