import json
import logging
import os
import traceback
from datetime import UTC, datetime
from pathlib import Path

FILE_NAME_FORMAT = "pipeline-%Y-%m-%d.jsonl"

logger = logging.getLogger(__name__)


def write(message, error):
    folder = os.environ.get("ERROR_LOG_DIR")
    if not folder:
        return
    now = datetime.now(UTC)
    try:
        line = {
            "occurred_at": now.isoformat(),
            "service": "PIPELINE",
            "user_id": None,
            "message": message,
            "cause": f"{type(error).__name__}: {error}" if error else None,
            "detail": "".join(traceback.format_exception(error)) if isinstance(error, BaseException) else None,
        }
        data = (json.dumps(line, ensure_ascii=False) + "\n").encode(errors="replace")
        _append(Path(folder) / now.strftime(FILE_NAME_FORMAT), data)
    except Exception:
        logger.exception("오류 기록을 파일에 적지 못했습니다.")


def _append(path, data):
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o644)
    try:
        os.write(descriptor, data)
    finally:
        os.close(descriptor)
