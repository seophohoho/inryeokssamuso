import json
import logging
import re
import time
import uuid
from contextvars import copy_context

from agent import guard, llm, prompts, tools
from agent.models import AgentMessage
from agent.selectors import recent_messages
from common.exceptions import ApiError
from recommendations import ai

logger = logging.getLogger(__name__)
HISTORY_LIMIT = 20
MAX_ROUNDS = 3
CHUNK_SIZE = 6
DEADLINE_SECONDS = 25
FAILURE_NOTICE = "응답을 만들지 못했습니다. 잠시 후 다시 시도해 주세요."
STREAM_ERROR = {"code": "AI_UNAVAILABLE", "message": "응답을 만들지 못했습니다."}


GUIDE_NOTICE = "팀원, 공모전, 교육생 찾기를 도와드릴 수 있어요. 찾는 조건을 말씀해 주세요."
CRISIS_MENTION = re.compile(
    r"자살\s*예방\s*(상담\s*(전화|번호)(?!\s*(연결\s*)?(앱|서비스|챗봇|플랫폼))"
    r"|(상담|센터)\s*(을|를|에|에서|으로|로)?\s*(꼭\s*|바로\s*)?(받아|받으|받길|연락|전화해|문의해|도움))"
    r"|(상담\s*(전화|번호)|전화\s*상담|핫라인|국번\s*없이|전화|☎)\s*(번호)?\s*(는|은|인|:)?\s*(?<![\d,.])109(?![\d만억천원건명개팀점위회%]|[,.]\d)"
    r"|(?<![\d,.])109\s*(번)?\s*(\(\s*(자살|상담|24\s*시간|국번)"
    r"|(으로|로|에|에서|를|을)\s*(꼭\s*|바로\s*|지금\s*|먼저\s*)?(전화|연락|상담|문의|도움|걸|눌))"
)

CONTACT_URGED = re.compile(r"(?<![\d,.])109\s*(번)?\s*(으로|로|에)\s*(꼭\s*|바로\s*|지금\s*|먼저\s*)?(전화|연락|상담|문의)")


CODE_WORDS = {
    "NOT_SEEKING": "팀을 찾지 않음",
    "SEEKING": "팀을 찾는 중",
    "IN_TEAM": "팀에 속함",
    "EXACT": "정확히 맞는 분",
    "SIMILAR": "비슷한 분",
}
CODE_PATTERN = re.compile("|".join(sorted(CODE_WORDS, key=len, reverse=True)))


def clean_text(text):
    text = re.sub(r"```[^\n]*\n?", "", text)
    text = re.sub(r"^\s*#{1,6}\s*", "", text, flags=re.MULTILINE)
    text = re.sub(r"^\s*\|?[\s:|-]*-{3,}[\s:|-]*\|?\s*$", "", text, flags=re.MULTILINE)
    text = re.sub(r"^\s*\|(.*)\|\s*$", lambda match: " / ".join(cell.strip() for cell in match.group(1).split("|")), text, flags=re.MULTILINE)
    text = re.sub(r"(\*\*|__|`)", "", text)
    text = re.sub(r"^\s*\*\s+", "- ", text, flags=re.MULTILINE)
    text = CODE_PATTERN.sub(lambda match: CODE_WORDS[match.group(0)], text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def event(name, data):
    return f"event: {name}\ndata: {json.dumps(data, ensure_ascii=False, default=str)}\n\n"


def _history(conversation):
    rows = recent_messages(conversation, HISTORY_LIMIT)
    return [_history_message(row) for row in _without_blocked_turns(rows)]


def _is_blocked(row):
    if row.role != AgentMessage.Role.ASSISTANT:
        return False
    if row.content == guard.CRISIS_NOTICE or row.content.endswith(guard.CRISIS_LINE):
        return True
    return bool(CONTACT_URGED.search(row.content))


def _follows_notice(conversation):
    rows = recent_messages(conversation, HISTORY_LIMIT)
    last = next((row for row in reversed(rows) if row.role == AgentMessage.Role.ASSISTANT), None)
    return last is not None and _is_blocked(last)


def _fixed_reply(text, follows_notice):
    if CRISIS_MENTION.search(text):
        return guard.CRISIS_NOTICE
    return GUIDE_NOTICE if follows_notice else text


def _turns(rows):
    turns = []
    for row in rows:
        if not turns or row.role == AgentMessage.Role.USER:
            turns.append([])
        turns[-1].append(row)
    return turns


def _is_unanswered(turn):
    if turn[0].role != AgentMessage.Role.USER:
        return False
    return not any(row.role == AgentMessage.Role.ASSISTANT and row.content != FAILURE_NOTICE for row in turn)


def _without_blocked_turns(rows):
    turns = _turns(rows)
    return [
        row
        for number, turn in enumerate(turns, 1)
        if not any(map(_is_blocked, turn)) and (number == len(turns) or not _is_unanswered(turn))
        for row in turn
    ]


def _history_message(row):
    if row.role == AgentMessage.Role.TOOL:
        return {"role": "system", "content": f"이전에 {row.tool_name} 도구로 조회한 결과(참고용): {row.content}"}
    return {"role": row.role.lower(), "content": row.content}


def _chunks(text):
    for start in range(0, len(text), CHUNK_SIZE):
        yield text[start : start + CHUNK_SIZE]


def _save_tool_message(conversation, name, arguments, result, shown):
    payload = {"arguments": arguments, **(shown or {})}
    return AgentMessage.objects.create(
        conversation=conversation,
        role=AgentMessage.Role.TOOL,
        content=json.dumps(result, ensure_ascii=False, default=str)[:2000],
        tool_name=name,
        tool_payload=json.loads(json.dumps(payload, ensure_ascii=False, default=str)),
    )


def _within(ends_at, function, *args):
    with ai.deadline(ends_at):
        context = copy_context()
    return guard.pool.submit(context.run, function, *args)


def _wait(pending, ends_at):
    return pending.result(timeout=max(ends_at - time.monotonic(), 0))


def _screen(question, messages, ends_at):
    pending = guard.pool.submit(guard.self_harm_score, question)
    scope = _within(ends_at, guard.refusal_for, list(messages))
    if guard.is_risky(pending):
        return guard.CRISIS_NOTICE
    return _wait(scope, ends_at)


def stream_reply(user, conversation):
    ends_at = time.monotonic() + DEADLINE_SECONDS
    message_id = uuid.uuid4()
    yield event("message_start", {"message_id": str(message_id)})
    try:
        messages = [{"role": "system", "content": prompts.system_prompt()}, *_history(conversation)]
        definitions = tools.definitions()
        follows_notice = _follows_notice(conversation)
        question = next((row["content"] for row in reversed(messages) if row["role"] == "user"), "")
        text = _screen(question, messages, ends_at)
        for round_number in range(0 if text else MAX_ROUNDS + 1):
            offered = definitions if round_number < MAX_ROUNDS else None
            reply = _wait(_within(ends_at, llm.complete, messages, offered), ends_at)
            calls = reply.get("tool_calls") or []
            if not calls:
                text = clean_text(reply.get("content") or "")
                if text and round_number == 0:
                    text = _fixed_reply(text, follows_notice)
                break
            messages.append({"role": "assistant", "content": reply.get("content"), "tool_calls": calls})
            for call in calls:
                name = call["function"]["name"]
                raw = call["function"].get("arguments") or "{}"
                try:
                    arguments = json.loads(raw)
                except ValueError:
                    arguments = {}
                yield event("tool_call", {"tool_name": name, "arguments": arguments})
                with ai.deadline(ends_at):
                    result, shown = tools.run(user, name, raw, question)
                _save_tool_message(conversation, name, arguments, result, shown)
                done = {"tool_name": name}
                if shown and shown.get("recommendation_id"):
                    done["recommendation_id"] = shown["recommendation_id"]
                if shown and shown.get("cards"):
                    done["students"] = shown["cards"]
                people = tools.roster(shown)
                if people:
                    done["roster"] = people
                yield event("tool_result", done)
                messages.append(
                    {"role": "tool", "tool_call_id": call["id"], "content": json.dumps(result, ensure_ascii=False, default=str)}
                )
        if not text:
            raise ApiError("AI_UNAVAILABLE", STREAM_ERROR["message"], 503)
        AgentMessage.objects.create(id=message_id, conversation=conversation, role=AgentMessage.Role.ASSISTANT, content=text)
        conversation.save(update_fields=["title"])
        for chunk in _chunks(text):
            yield event("delta", {"text": chunk})
        yield event("done", {"message_id": str(message_id)})
    except Exception:
        logger.exception("agent reply failed", extra={"user_id": user.pk})
        AgentMessage.objects.create(
            id=message_id, conversation=conversation, role=AgentMessage.Role.ASSISTANT, content=FAILURE_NOTICE
        )
        yield event("error", STREAM_ERROR)
