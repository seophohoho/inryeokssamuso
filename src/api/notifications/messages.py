PREFIX = "[인력싸무소]"


def post_contact(nickname, username, title):
    return f"{PREFIX} {_code(nickname)} 님이 {_code(title)} 모집글을 보고 함께 팀을 하고 싶어 합니다. {_reply_to(username)}"


def student_contact(nickname, username):
    return f"{PREFIX} {_code(nickname)} 님이 함께 팀을 하고 싶어 합니다. {_reply_to(username)}"


def post_receipt(nickname, username, title):
    return f"{PREFIX} {_code(nickname)} 님에게 {_code(title)} 모집글로 연락을 보냈습니다. {_reply_from(username)}"


def student_receipt(nickname, username):
    return f"{PREFIX} {_code(nickname)} 님에게 연락을 보냈습니다. {_reply_from(username)}"


def _reply_to(username):
    return f"관심이 있으면 @{username} 에게 답장해 주세요."


def _reply_from(username):
    return f"답장은 @{username} 님이 Mattermost로 직접 보냅니다."


def _code(text):
    return f"`{' '.join(_without_backticks(text).split())}`"


def _without_backticks(text):
    return text.replace("`", "'")
