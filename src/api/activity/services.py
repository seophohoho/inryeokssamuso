import json
import logging
import os
import uuid
from datetime import UTC
from pathlib import Path

from django.conf import settings
from django.utils import timezone

from activity.models import ActivityEvent

FILE_NAME_FORMAT = "%Y%m%dT%H%M.jsonl"

logger = logging.getLogger(__name__)


def record_login(user_id, mode):
    _append(user_id, ActivityEvent.Kind.LOGIN, mode)


def record_view(user_id, kind, mode, target_id):
    _append(user_id, kind, mode, target_id=str(target_id))


def record_search(user_id, kind, mode, keyword, result_count):
    if keyword:
        _append(user_id, kind, mode, keyword=keyword, result_count=result_count)


def _append(user_id, kind, mode, target_id=None, keyword=None, result_count=None):
    if not settings.ACTIVITY_LOG_DIR:
        return
    now = timezone.now().astimezone(UTC)
    event = {
        "id": str(uuid.uuid4()),
        "user_id": str(user_id),
        "kind": str(kind),
        "mode": mode,
        "occurred_at": now.isoformat(),
        "target_id": target_id,
        "keyword": keyword,
        "result_count": result_count,
    }
    line = json.dumps(event, ensure_ascii=False) + "\n"
    try:
        _write(Path(settings.ACTIVITY_LOG_DIR) / now.strftime(FILE_NAME_FORMAT), line.encode())
    except OSError:
        logger.exception("활동 로그를 파일에 적지 못했습니다.", extra={"user_id": user_id})


def _write(path, data):
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o644)
    try:
        os.write(descriptor, data)
    finally:
        os.close(descriptor)
