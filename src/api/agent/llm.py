from common.exceptions import ApiError
from recommendations import ai

TIMEOUT_SECONDS = 25
UNAVAILABLE = "Agent를 잠시 사용할 수 없습니다."


def complete(messages, tools):
    payload = {"model": ai.chat_model(), "messages": messages}
    if tools:
        payload["tools"] = tools
    try:
        result = ai.post("/chat/completions", payload, TIMEOUT_SECONDS)
        return result["choices"][0]["message"]
    except ApiError as error:
        raise ApiError("AI_UNAVAILABLE", UNAVAILABLE, 503) from error
    except (KeyError, IndexError, TypeError) as error:
        raise ApiError("AI_UNAVAILABLE", UNAVAILABLE, 503) from error
