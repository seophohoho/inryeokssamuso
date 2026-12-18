PREFIX = "[인력싸무소]"


def post_contact(nickname, username, title):
    return f"{PREFIX} {_code(nickname)} 님이 {_code(title)} 모집글을 보고 연락을 원합니다. {_reply_to(username)}"


def student_contact(nickname, username):
    return f"{PREFIX} {_code(nickname)} 님이 함께할 팀원을 찾다가 연락을 원합니다. {_reply_to(username)}"


def _reply_to(username):
    return f"@{username} 에게 메시지를 보내 주세요."


def _code(text):
    return f"`{' '.join(_without_backticks(text).split())}`"


def _without_backticks(text):
    return text.replace("`", "'")
