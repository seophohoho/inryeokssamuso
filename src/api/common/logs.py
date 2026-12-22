import json
import logging
import os
from datetime import UTC, datetime
from pathlib import Path

from django.conf import settings

FILE_NAME_FORMAT = "api-%Y-%m-%d.jsonl"


class ErrorFileHandler(logging.Handler):
    def emit(self, record):
        if not settings.ERROR_LOG_DIR:
            return
        try:
            occurred_at = datetime.fromtimestamp(record.created, UTC)
            line = json.dumps(self._line(record, occurred_at), ensure_ascii=False) + "\n"
            _append(Path(settings.ERROR_LOG_DIR) / occurred_at.strftime(FILE_NAME_FORMAT), line.encode(errors="replace"))
        except Exception:
            self.handleError(record)

    def _line(self, record, occurred_at):
        error = record.exc_info[1] if record.exc_info else None
        origin = _origin(error)
        return {
            "occurred_at": occurred_at.isoformat(),
            "service": "API",
            "user_id": _user_id(record),
            "message": record.getMessage(),
            "cause": f"{type(origin).__name__}: {origin}" if origin else None,
            "detail": logging.Formatter().formatException(record.exc_info) if error else None,
        }


def _origin(error):
    while error and error.__cause__:
        error = error.__cause__
    return error


def _user_id(record):
    try:
        user_id = getattr(record, "user_id", None) or record.request.user.pk
        return str(user_id) if user_id else None
    except Exception:
        return None


def _append(path, data):
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o644)
    try:
        os.write(descriptor, data)
    finally:
        os.close(descriptor)
