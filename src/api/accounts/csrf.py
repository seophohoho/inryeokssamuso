from rest_framework.authentication import CSRFCheck
from rest_framework.permissions import BasePermission


def enforce_csrf(request):
    from common.exceptions import ApiError

    raw_request = getattr(request, "_request", request)
    check = CSRFCheck(lambda _request: None)
    check.process_request(raw_request)
    reason = check.process_view(raw_request, None, (), {})
    if reason:
        raise ApiError("CSRF_FAILED", "페이지를 새로 고친 뒤 다시 시도해 주세요.", 403)


class CsrfProtected(BasePermission):
    def has_permission(self, request, view):
        enforce_csrf(request)
        return True
