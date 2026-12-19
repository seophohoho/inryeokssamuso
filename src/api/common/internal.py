from hmac import compare_digest

from django.conf import settings
from rest_framework.permissions import BasePermission
from rest_framework.views import APIView

from common.exceptions import ApiError


class HasInternalKey(BasePermission):
    def has_permission(self, request, view):
        key = request.headers.get("X-Internal-Key", "")
        if not compare_digest(key.encode(), settings.INTERNAL_API_KEY.encode()):
            raise ApiError("INTERNAL_AUTH_FAILED", "내부 인증에 실패했습니다.", 401)
        return True


class InternalAPIView(APIView):
    authentication_classes = []
    permission_classes = [HasInternalKey]
