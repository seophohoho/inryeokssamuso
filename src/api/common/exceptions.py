from django.core.exceptions import PermissionDenied
from django.http import Http404
from django.utils.log import log_response
from rest_framework import exceptions
from rest_framework.views import exception_handler as drf_exception_handler

from common.responses import failure


class ApiError(exceptions.APIException):
    def __init__(self, code, message, status_code=400):
        super().__init__(detail=message, code=code)
        self.error_code = code
        self.message = message
        self.status_code = status_code


def exception_handler(exc, context):
    response = drf_exception_handler(exc, context)
    if response is None:
        return None

    response = _failure(exc, response)
    if response.status_code >= 500:
        request = context["request"]
        log_response(
            "%s: %s", response.reason_phrase, request.path, response=response, request=request, exception=exc
        )
    return response


def _failure(exc, response):
    headers = dict(response.items())
    headers.pop("Content-Type", None)

    if isinstance(exc, ApiError):
        return failure(exc.error_code, exc.message, exc.status_code, headers=headers)
    if isinstance(exc, exceptions.ValidationError):
        return failure(
            "VALIDATION_ERROR", "입력값을 확인해 주세요.", 400, fields=_flatten(exc.detail), headers=headers
        )
    if isinstance(exc, (exceptions.NotAuthenticated, exceptions.AuthenticationFailed)):
        return failure("AUTH_REQUIRED", "로그인이 필요합니다.", 401, headers=headers)
    if isinstance(exc, (exceptions.PermissionDenied, PermissionDenied)):
        return failure("FORBIDDEN", "권한이 없습니다.", 403, headers=headers)
    if isinstance(exc, (exceptions.NotFound, Http404)):
        return failure("NOT_FOUND", "찾을 수 없습니다.", 404, headers=headers)

    code = getattr(exc, "default_code", "error").upper()
    return failure(code, str(exc.detail), response.status_code, headers=headers)


def _flatten(detail, prefix=""):
    if isinstance(detail, dict):
        fields = {}
        for key, value in detail.items():
            fields.update(_flatten(value, f"{prefix}.{key}" if prefix else str(key)))
        return fields
    if isinstance(detail, list):
        if any(isinstance(item, (dict, list)) for item in detail):
            fields = {}
            for index, item in enumerate(detail):
                if item:
                    fields.update(_flatten(item, f"{prefix}.{index}" if prefix else str(index)))
            return fields
        return {prefix or "non_field_errors": [str(item) for item in detail]}
    return {prefix or "non_field_errors": [str(detail)]}
