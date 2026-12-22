import json
import logging
import os
import urllib.request
from http.client import HTTPException

logger = logging.getLogger(__name__)

API_URL = "https://api.telegram.org/bot{}/sendMessage"
TIMEOUT_SECONDS = 10


def send(text):
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "")
    if not token or not chat_id:
        logger.info("텔레그램 설정이 없어 알림을 보내지 않습니다.")
        return False
    body = json.dumps({"chat_id": chat_id, "text": text}).encode()
    try:
        request = urllib.request.Request(
            API_URL.format(token), data=body, headers={"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS):
            return True
    except (OSError, ValueError, HTTPException) as error:
        logger.warning("텔레그램 알림을 보내지 못했습니다: %s", type(error).__name__)
        return False
