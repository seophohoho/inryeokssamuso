import http.client
import json
import os
import urllib.error
import urllib.request

from common.exceptions import ApiError

DEFAULT_BASE_URL = "https://gms.ssafy.io/gmsapi/api.openai.com/v1"
DEFAULT_CHAT_MODEL = "gpt-5.4-nano"
EMBEDDING_MODEL = "text-embedding-3-small"
EMBEDDING_TIMEOUT = 15
CHAT_TIMEOUT = 20
MAX_QUERY_CHARS = 6000
UNAVAILABLE = "추천을 잠시 사용할 수 없습니다."


def chat_model():
    return os.environ.get("LLM_MODEL") or DEFAULT_CHAT_MODEL


def _unavailable(error=None):
    return ApiError("AI_UNAVAILABLE", UNAVAILABLE, 503)


def _post(path, payload, timeout):
    key = os.environ.get("LLM_API_KEY")
    if not key:
        raise _unavailable()
    base_url = (os.environ.get("LLM_BASE_URL") or DEFAULT_BASE_URL).rstrip("/")
    request = urllib.request.Request(
        f"{base_url}{path}",
        data=json.dumps(payload).encode(),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read())
    except (OSError, http.client.HTTPException, ValueError) as error:
        raise _unavailable() from error


def embed(text):
    result = _post("/embeddings", {"model": EMBEDDING_MODEL, "input": [text[:MAX_QUERY_CHARS]]}, EMBEDDING_TIMEOUT)
    try:
        return result["data"][0]["embedding"]
    except (KeyError, IndexError, TypeError) as error:
        raise _unavailable() from error


def chat(messages):
    result = _post("/chat/completions", {"model": chat_model(), "messages": messages}, CHAT_TIMEOUT)
    try:
        return result["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as error:
        raise _unavailable() from error
