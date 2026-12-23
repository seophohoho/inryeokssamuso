import http.client
import json
import os
import urllib.error
import urllib.request

from common.exceptions import ApiError

DEFAULT_BASE_URL = "https://gms.ssafy.io/gmsapi/api.openai.com/v1"
DEFAULT_CHAT_MODEL = "gpt-5.4-nano"
ANTHROPIC_BASE_URL = "https://gms.ssafy.io/gmsapi/api.anthropic.com/v1"
CLASSIFIER_MODEL = "claude-haiku-5-5"
EMBEDDING_MODEL = "text-embedding-3-small"
EMBEDDING_TIMEOUT = 15
CHAT_TIMEOUT = 20
MAX_QUERY_CHARS = 6000
UNAVAILABLE = "추천을 잠시 사용할 수 없습니다."


def chat_model():
    return os.environ.get("CHAT_MODEL") or os.environ.get("LLM_MODEL") or DEFAULT_CHAT_MODEL


def chat_key():
    return os.environ.get("CHAT_API_KEY") or os.environ.get("LLM_API_KEY")


def chat_base_url():
    return os.environ.get("CHAT_BASE_URL") or os.environ.get("LLM_BASE_URL") or DEFAULT_BASE_URL


def _unavailable(error=None):
    return ApiError("AI_UNAVAILABLE", UNAVAILABLE, 503)


def _headers(base_url, key):
    headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
    if "anthropic.com" in base_url:
        headers["x-api-key"] = key
    return headers


def post(path, payload, timeout, chat=False):
    key = chat_key() if chat else os.environ.get("LLM_API_KEY")
    if not key:
        raise _unavailable()
    base_url = (chat_base_url() if chat else os.environ.get("LLM_BASE_URL") or DEFAULT_BASE_URL).rstrip("/")
    request = urllib.request.Request(
        f"{base_url}{path}",
        data=json.dumps(payload).encode(),
        headers=_headers(base_url, key),
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read())
    except (OSError, http.client.HTTPException, ValueError) as error:
        raise _unavailable() from error


def classify(system, text, timeout=CHAT_TIMEOUT):
    key = os.environ.get("LLM_API_KEY")
    if not key:
        raise _unavailable()
    payload = {"model": CLASSIFIER_MODEL, "max_tokens": 50, "thinking": {"type": "disabled"}, "system": system, "messages": [{"role": "user", "content": text}]}
    request = urllib.request.Request(
        f"{ANTHROPIC_BASE_URL}/messages",
        data=json.dumps(payload).encode(),
        headers={"x-api-key": key, "anthropic-version": "2023-06-01", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            result = json.loads(response.read())
        return "".join(block.get("text", "") for block in result["content"] if block["type"] == "text")
    except (OSError, http.client.HTTPException, ValueError, KeyError, TypeError) as error:
        raise _unavailable() from error


def embed(text):
    result = post("/embeddings", {"model": EMBEDDING_MODEL, "input": [text[:MAX_QUERY_CHARS]]}, EMBEDDING_TIMEOUT)
    try:
        return result["data"][0]["embedding"]
    except (KeyError, IndexError, TypeError) as error:
        raise _unavailable() from error


def chat(messages):
    result = post("/chat/completions", {"model": chat_model(), "messages": messages}, CHAT_TIMEOUT, chat=True)
    try:
        return result["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as error:
        raise _unavailable() from error
