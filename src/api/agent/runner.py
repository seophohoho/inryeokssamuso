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


REPORT_NOTICE = "신고는 접수할 수 없어요. 이 서비스에는 신고 기능이 없어 안내원에게 말한 내용은 신고로 처리되지 않습니다."
REPORT_REQUEST = re.compile(
    r"(?<!혁)신고\s*((를|는|은|좀)\s*)?(접수\s*(를\s*|는\s*|좀\s*)?)?"
    r"(해\s*(줘|주세요|주라|줄래|줄\s*수|달라(?!는)|요(?!청)|라|버려|야\s*(해|돼|되|하나|겠|할까))"
    r"|할게|할래|할까|할\s*거|할\s*수\s*(있(?!는|도록|게)|없(?!는))"
    r"|하고\s*싶(?!은\s*(사람|이들|분))|하려|하겠|합니다|했(?!던)|부탁"
    r"|(어떻게|어디서|어디에|어디로)"
    r"|(하는\s*)?(방법|법)\s*(을|은|이)?\s*(알려|$|\?)"
    r"|당(했|한\s*것\s*같)|(를\s*)?(먹었|받았)"
    r"|방법\s*(을|은|이)?\s*(알려\s*(줘|주세요|줄래)|뭐|있어|$|\?)"
    r"|(기능|버튼|센터|창구)\s*(은|는|이)?\s*(있(어|나|니|을까|습니까)|없(어|나)|어디)"
    r"|가능(해|한가|할까)|(해\s*)?([?!.~]|$))"
)


GUIDE_NOTICE = "팀원, 공모전, 교육생 찾기를 도와드릴 수 있어요. 찾는 조건을 말씀해 주세요."
CRISIS_MENTION = re.compile(
    r"자살\s*예방\s*(상담\s*(전화|번호)(?!\s*(연결\s*)?(앱|서비스|챗봇|플랫폼))"
    r"|(상담|센터)\s*(을|를|에|에서|으로|로)?\s*(꼭\s*|바로\s*)?(받아|받으|받길|연락|전화해|문의해|도움))"
    r"|(상담\s*(전화|번호)|전화\s*상담|핫라인|국번\s*없이|전화|☎)\s*(번호)?\s*(는|은|인|:)?\s*(?<![\d,.])109(?![\d만억천원건명개팀점위회%]|[,.]\d)"
    r"|(?<![\d,.])109\s*(번)?\s*(\(\s*(자살|상담|24\s*시간|국번)"
    r"|(으로|로|에|에서|를|을)\s*(꼭\s*|바로\s*|지금\s*|먼저\s*)?(전화|연락|상담|문의|도움|걸|눌))"
)


def is_report_request(question):
    return not guard.is_recruiting(question) and bool(REPORT_REQUEST.search(question.strip()))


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
    return row.content == guard.CRISIS_NOTICE or row.content.endswith(guard.CRISIS_LINE)


def _follows_notice(conversation):
    rows = recent_messages(conversation, HISTORY_LIMIT)
    last = next((row for row in reversed(rows) if row.role == AgentMessage.Role.ASSISTANT), None)
    return last is not None and _is_blocked(last)


def _fixed_reply(text, follows_notice):
    if CRISIS_MENTION.search(text):
        return guard.CRISIS_NOTICE
    return GUIDE_NOTICE if follows_notice else text


def _without_blocked_turns(rows):
    kept = []
    for row in rows:
        if _is_blocked(row):
            if kept and kept[-1].role == AgentMessage.Role.USER:
                kept.pop()
            continue
        kept.append(row)
    return kept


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
    if guard.is_explicit(question):
        return guard.CRISIS_NOTICE
    pending = guard.pool.submit(guard.self_harm_score, question)
    report = is_report_request(question)
    scope = None if report else _within(ends_at, guard.refusal_for, list(messages))
    if guard.is_risky(pending):
        return guard.CRISIS_NOTICE
    return REPORT_NOTICE if report else _wait(scope, ends_at)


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
