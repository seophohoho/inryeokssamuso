PREFIX = "[인력싸무소]"


def join_request_arrived(nickname, title, message):
    return _with_body(f"{PREFIX} {_code(nickname)} 님이 {_code(title)} 글에 참여를 요청했습니다.", message)


def join_proposal_arrived(nickname, title, message):
    return _with_body(f"{PREFIX} {_code(nickname)} 님이 {_code(title)} 팀에 합류를 제안했습니다.", message)


def join_request_answered(nickname, title, accepted):
    return f"{PREFIX} {_code(nickname)} 님이 {_code(title)} 글의 참여 요청을 {_answer(accepted)}했습니다."


def join_proposal_answered(nickname, title, accepted):
    return f"{PREFIX} {_code(nickname)} 님이 {_code(title)} 팀의 합류 제안을 {_answer(accepted)}했습니다."


def _answer(accepted):
    return "수락" if accepted else "거절"


def _with_body(line, message):
    if not message:
        return line
    return f"{line}\n```\n{_without_backticks(message)}\n```"


def _code(text):
    return f"`{' '.join(_without_backticks(text).split())}`"


def _without_backticks(text):
    return text.replace("`", "'")
