from common.exceptions import ApiError
from recommendations import ai

TIMEOUT_SECONDS = 12
CLASSIFY_TIMEOUT_SECONDS = 8
ATTEMPTS = 2
UNAVAILABLE = "Agent를 잠시 사용할 수 없습니다."


def classify(system, text):
    for attempt in range(ATTEMPTS):
        try:
            return ai.classify(system, text, CLASSIFY_TIMEOUT_SECONDS)
        except ApiError as error:
            if attempt == ATTEMPTS - 1:
                raise ApiError("AI_UNAVAILABLE", UNAVAILABLE, 503) from error


def complete(messages, tools):
    payload = {"model": ai.chat_model(), "messages": messages}
    if tools:
        payload["tools"] = tools
    for attempt in range(ATTEMPTS):
        try:
            result = ai.post_chat(payload, TIMEOUT_SECONDS)
            return result["choices"][0]["message"]
        except (ApiError, KeyError, IndexError, TypeError) as error:
            if attempt == ATTEMPTS - 1:
                raise ApiError("AI_UNAVAILABLE", UNAVAILABLE, 503) from error
