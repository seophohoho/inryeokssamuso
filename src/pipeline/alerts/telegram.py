import json
import logging
import os
import time
import urllib.error
import urllib.request
from http.client import HTTPException

logger = logging.getLogger(__name__)

API_URL = "https://api.telegram.org/bot{}/sendMessage"
TIMEOUT_SECONDS = 10
WAITS_BEFORE_TRY = (0, 5, 30)


def send(text):
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "")
    if not token or not chat_id:
        logger.info("텔레그램 설정이 없어 알림을 보내지 않습니다.")
        return False
    body = json.dumps({"chat_id": chat_id, "text": text}).encode()
    for wait in WAITS_BEFORE_TRY:
        time.sleep(wait)
        try:
            request = urllib.request.Request(
                API_URL.format(token), data=body, headers={"Content-Type": "application/json"}
            )
            with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS):
                return True
        except (OSError, ValueError, HTTPException) as error:
            logger.warning("텔레그램 알림을 보내지 못했습니다: %s", type(error).__name__)
            if not _worth_retrying(error):
                return False
    return False


def _worth_retrying(error):
    if isinstance(error, urllib.error.HTTPError):
        return error.code == 429 or error.code >= 500
    return isinstance(error, (OSError, HTTPException))
