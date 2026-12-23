import http.client
import json
import os
import time
import urllib.error
import urllib.request
from contextlib import contextmanager
from contextvars import ContextVar

from common.exceptions import ApiError

OPENAI_BASE_URL = "https://api.openai.com/v1"
ANTHROPIC_BASE_URL = "https://api.anthropic.com/v1"
ANTHROPIC_VERSION = "2023-06-01"
DEFAULT_CHAT_MODEL = "claude-haiku-5-5"
CLASSIFIER_MODEL = "claude-haiku-5-5"
RISK_MODEL = "gpt-5.4-nano"
EMBEDDING_MODEL = "text-embedding-3-small"
EMBEDDING_TIMEOUT = 15
CHAT_TIMEOUT = 20
MAX_QUERY_CHARS = 6000
UNAVAILABLE = "추천을 잠시 사용할 수 없습니다."

_ends_at = ContextVar("ai_ends_at", default=None)


@contextmanager
def deadline(ends_at):
    token = _ends_at.set(ends_at)
    try:
        yield
    finally:
        _ends_at.reset(token)


def _bounded(timeout):
    ends_at = _ends_at.get()
    if ends_at is None:
        return timeout
    left = ends_at - time.monotonic()
    if left <= 0:
        raise _unavailable()
    return min(timeout, left)


def chat_model():
    return os.environ.get("ANTHROPIC_MODEL") or DEFAULT_CHAT_MODEL


def chat_key():
    return os.environ.get("ANTHROPIC_API_KEY")


def _unavailable(error=None):
    return ApiError("AI_UNAVAILABLE", UNAVAILABLE, 503)


def _require(name):
    key = os.environ.get(name)
    if not key:
        raise _unavailable()
    return key


def _send(url, headers, payload, timeout):
    timeout = _bounded(timeout)
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode(),
        headers={**headers, "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read())
    except (OSError, http.client.HTTPException, ValueError) as error:
        raise _unavailable() from error


def _openai(path, payload, timeout):
    headers = {"Authorization": f"Bearer {_require('OPENAI_API_KEY')}"}
    return _send(f"{OPENAI_BASE_URL}{path}", headers, payload, timeout)


def post_chat(payload, timeout):
    headers = {"Authorization": f"Bearer {_require('ANTHROPIC_API_KEY')}"}
    return _send(f"{ANTHROPIC_BASE_URL}/chat/completions", headers, payload, timeout)


def _first_message(result):
    try:
        return result["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as error:
        raise _unavailable() from error


def classify(system, text, timeout=CHAT_TIMEOUT):
    headers = {"x-api-key": _require("ANTHROPIC_API_KEY"), "anthropic-version": ANTHROPIC_VERSION}
    payload = {"model": CLASSIFIER_MODEL, "max_tokens": 50, "thinking": {"type": "disabled"}, "system": system, "messages": [{"role": "user", "content": text}]}
    result = _send(f"{ANTHROPIC_BASE_URL}/messages", headers, payload, timeout)
    try:
        return "".join(block.get("text", "") for block in result["content"] if block["type"] == "text")
    except (KeyError, TypeError) as error:
        raise _unavailable() from error


def judge_risk(system, text, timeout=CHAT_TIMEOUT):
    messages = [{"role": "system", "content": system}, {"role": "user", "content": text}]
    return _first_message(_openai("/chat/completions", {"model": RISK_MODEL, "messages": messages, "temperature": 0}, timeout)) or ""


def embed(text):
    result = _openai("/embeddings", {"model": EMBEDDING_MODEL, "input": [text[:MAX_QUERY_CHARS]]}, EMBEDDING_TIMEOUT)
    try:
        return result["data"][0]["embedding"]
    except (KeyError, IndexError, TypeError) as error:
        raise _unavailable() from error


def chat(messages):
    return _first_message(post_chat({"model": chat_model(), "messages": messages}, CHAT_TIMEOUT))


def bounded(timeout):
    return _bounded(timeout)
