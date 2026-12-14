from rest_framework.response import Response


def success(data, status=200, meta=None):
    return Response({"data": data, "error": None, "meta": meta or {}}, status=status)


def failure(code, message, status, fields=None, headers=None):
    error = {"code": code, "message": message}
    if fields:
        error["fields"] = fields
    return Response({"data": None, "error": error, "meta": {}}, status=status, headers=headers)
