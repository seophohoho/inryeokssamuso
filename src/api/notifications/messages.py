HEADING = "## [ 📮 인력싸무소 ]\n인력싸무소에서 연락드립니다. 👋"
CUT_LINE = "✂️ " + " ".join("-" * 24)
ASK_REPLY = "💌 관심이 있으면 답장해 주세요."


def post_contact(nickname, username, title):
    return _message(
        f"🙌 {_person(nickname, username)}님이 {_code(title)} 모집글을 보고 **함께 팀을 하고 싶어 합니다.**", ASK_REPLY
    )


def student_contact(nickname, username):
    return _message(f"🙌 {_person(nickname, username)}님이 **함께 팀을 하고 싶어 합니다.**", ASK_REPLY)


def post_receipt(nickname, username, title):
    return _message(f"✅ {_person(nickname, username)}님에게 {_code(title)} 모집글로 **연락을 보냈습니다.**")


def student_receipt(nickname, username):
    return _message(f"✅ {_person(nickname, username)}님에게 **연락을 보냈습니다.**")


def _message(*parts):
    return f"\n\n{CUT_LINE}\n\n".join([HEADING, *parts])


def _person(nickname, username):
    return f"{_code(nickname)}(@{username})"


def _code(text):
    return f"`{' '.join(_without_backticks(text).split())}`"


def _without_backticks(text):
    return text.replace("`", "'")
