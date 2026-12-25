import re
import uuid
from dataclasses import dataclass
from datetime import timedelta

from django.conf import settings
from django.db import IntegrityError, transaction
from django.db.models import Case, DateTimeField, F, Q, Value, When
from django.utils import timezone

from accounts import selectors
from accounts.models import NICKNAME_CHANGE_LIMIT, MattermostVerification, RefreshToken, User
from accounts.tokens import (
    hash_refresh_token,
    hash_verification_code,
    hash_verification_token,
    issue_access_token,
    new_refresh_token,
    new_verification_code,
    new_verification_token,
    same_hash,
)
from common.exceptions import ApiError
from github_data import services as github_services
from profiles import photos
from profiles import services as profile_services
from recruitment.models import RecruitmentPost

CODE_TTL_SECONDS = 300
VERIFIED_TTL_SECONDS = 600
CODE_RESEND_SECONDS = 10
MAX_CODE_GENERATION_ATTEMPTS = 10
MAX_LOGIN_FAILURES = 5
LOGIN_LOCK_SECONDS = 300
DEFAULT_SLASH_COMMAND = "/inryeokssamuso"

EXACT_CODE_PATTERN = re.compile(r"^\d{6}$")
SPACED_CODE_PATTERN = re.compile(r"^\d{3}[\s-]\d{3}$")


@dataclass(frozen=True)
class Session:
    access_token: str
    refresh_token: str


def slash_command_name():
    raw = (settings.MATTERMOST_SLASH_COMMAND or DEFAULT_SLASH_COMMAND).strip()
    if not raw:
        return DEFAULT_SLASH_COMMAND
    return raw if raw.startswith("/") else f"/{raw}"


def verify_slash_token(token):
    allowed = settings.MATTERMOST_SLASH_TOKENS
    if not allowed:
        raise ApiError("MATTERMOST_UNAVAILABLE", "Mattermost 인증 설정이 준비되지 않았습니다.", 503)
    given = token if isinstance(token, str) else ""
    if not any([same_hash(expected, given) for expected in allowed]):
        raise ApiError("FORBIDDEN", "유효하지 않은 Mattermost 요청입니다.", 403)


def request_signup_code():
    return _issue_code(MattermostVerification.Purpose.SIGNUP)


def request_password_reset_code():
    return _issue_code(MattermostVerification.Purpose.PASSWORD_RESET)


def _generate_unique_code(now):
    for _ in range(MAX_CODE_GENERATION_ATTEMPTS):
        code = new_verification_code()
        code_hash = hash_verification_code(code)
        if not selectors.exists_active_verification_code(code_hash, now):
            return code, code_hash
    raise ApiError("SERVICE_UNAVAILABLE", "인증 코드를 발급할 수 없습니다. 잠시 후 다시 시도해 주세요.", 503)


def _issue_code(purpose):
    if not settings.MATTERMOST_SLASH_TOKENS:
        raise ApiError("MATTERMOST_UNAVAILABLE", "Mattermost 인증 설정이 준비되지 않았습니다.", 503)
    now = timezone.now()
    code, code_hash = _generate_unique_code(now)
    verification_token = new_verification_token()
    MattermostVerification.objects.create(
        code_hash=code_hash,
        session_token_hash=hash_verification_token(verification_token),
        purpose=purpose,
        expires_at=now + timedelta(seconds=CODE_TTL_SECONDS),
    )
    return {
        "verification_token": verification_token,
        "code": code,
        "command": slash_command_name(),
        "expires_in": CODE_TTL_SECONDS,
        "resend_after": CODE_RESEND_SECONDS,
    }


def _parse_slash_code(text):
    raw = (text or "").strip()
    if EXACT_CODE_PATTERN.match(raw):
        return raw
    if SPACED_CODE_PATTERN.match(raw):
        return re.sub(r"[\s-]+", "", raw)
    parts = raw.split()
    if len(parts) == 2 and parts[0].lower() in {"인증", "verify"} and EXACT_CODE_PATTERN.match(parts[1]):
        return parts[1]
    return None


def verify_slash_command(*, mattermost_user_id, mattermost_username, text):
    command = slash_command_name()
    code = _parse_slash_code(text)
    if code is None:
        return (
            f"사용법: `{command} <6자리 인증 코드>`\n"
            "인력싸무소 화면에 표시된 6자리 숫자를 입력해 주세요."
        )
    now = timezone.now()
    verification = selectors.get_pending_verification_by_code_hash(hash_verification_code(code))
    if verification is None:
        return "유효하지 않거나 이미 사용한 인증 코드입니다. 웹 화면에서 새 코드를 발급받아 주세요."
    if verification.expires_at <= now:
        return "인증 코드가 만료되었습니다. 웹 화면에서 새 코드를 발급받아 주세요."
    mm_user_id = (mattermost_user_id or "").strip() or None
    active_user = selectors.get_active_user_by_mattermost(mm_user_id, mattermost_username)
    if verification.purpose == MattermostVerification.Purpose.SIGNUP and active_user is not None:
        return (
            f"이미 가입된 Mattermost 계정(@{mattermost_username})입니다. "
            "로그인하거나 비밀번호 재설정을 이용해 주세요."
        )
    if verification.purpose == MattermostVerification.Purpose.PASSWORD_RESET and active_user is None:
        return (
            f"가입된 계정이 없는 Mattermost 계정(@{mattermost_username})입니다. "
            "먼저 회원가입을 진행해 주세요."
        )
    new_expires_at = max(verification.expires_at, now + timedelta(seconds=VERIFIED_TTL_SECONDS))
    updated = MattermostVerification.objects.filter(
        pk=verification.pk,
        verified_at__isnull=True,
        consumed_at__isnull=True,
        expires_at__gt=now,
    ).update(
        mattermost_user_id=mm_user_id,
        mattermost_username=mattermost_username,
        verified_at=now,
        expires_at=new_expires_at,
    )
    if updated == 0:
        return "이미 처리되었거나 만료된 인증 코드입니다. 웹 화면에서 새 코드를 발급받아 주세요."
    if verification.purpose == MattermostVerification.Purpose.SIGNUP:
        return (
            f"`@{mattermost_username}` 계정의 회원가입 인증이 완료되었습니다.\n"
            "인력싸무소 화면으로 돌아가 가입을 마무리해 주세요."
        )
    return (
        f"`@{mattermost_username}` 계정의 비밀번호 재설정 인증이 완료되었습니다.\n"
        "인력싸무소 화면으로 돌아가 새 비밀번호를 입력해 주세요."
    )


def get_verification_status(verification_token):
    verification = selectors.get_verification_by_session_token_hash(hash_verification_token(verification_token))
    if verification is None:
        raise ApiError("INVALID_VERIFICATION", "인증 요청을 찾을 수 없습니다.", 400)
    now = timezone.now()
    if verification.consumed_at is not None:
        return {"status": "CONSUMED", "mattermost_username": None, "expires_in": 0}
    if verification.expires_at <= now:
        return {"status": "EXPIRED", "mattermost_username": None, "expires_in": 0}
    remaining = max(0, int((verification.expires_at - now).total_seconds()))
    if verification.verified_at is not None:
        return {
            "status": "VERIFIED",
            "mattermost_username": verification.mattermost_username,
            "expires_in": remaining,
        }
    return {"status": "PENDING", "mattermost_username": None, "expires_in": remaining}


def _check_verified_token(purpose, verification_token):
    verification = selectors.get_verification_by_session_token_hash(hash_verification_token(verification_token))
    if verification is None or verification.purpose != purpose:
        raise ApiError("INVALID_VERIFICATION", "유효하지 않은 인증 요청입니다.", 400)
    if verification.consumed_at is not None:
        raise ApiError("INVALID_VERIFICATION", "이미 사용한 인증 요청입니다.", 400)
    if verification.expires_at <= timezone.now():
        raise ApiError("CODE_EXPIRED", "인증이 만료되었습니다. 새 코드를 발급받아 주세요.", 400)
    if verification.verified_at is None or not verification.mattermost_username:
        raise ApiError("VERIFICATION_PENDING", "Mattermost에서 인증 명령을 먼저 입력해 주세요.", 400)
    return verification


def _consume_code(verification, now):
    consumed = MattermostVerification.objects.filter(
        pk=verification.pk,
        verified_at__isnull=False,
        consumed_at__isnull=True,
        expires_at__gt=now,
    ).update(consumed_at=now)
    if consumed == 0:
        raise ApiError("INVALID_VERIFICATION", "이미 사용했거나 만료된 인증 요청입니다.", 400)


def _issue_session(user, session_id):
    raw = new_refresh_token()
    RefreshToken.objects.create(
        user=user,
        session_id=session_id,
        token_hash=hash_refresh_token(raw),
        expires_at=timezone.now() + timedelta(seconds=settings.AUTH_REFRESH_TOKEN_SECONDS),
    )
    return Session(access_token=issue_access_token(user.pk, session_id), refresh_token=raw)


def _revoke_all_tokens(user_id, now):
    RefreshToken.objects.filter(user_id=user_id, revoked_at__isnull=True).update(revoked_at=now)


def sign_up(*, verification_token, login_id, password, affiliation, photo=None):
    verification = _check_verified_token(MattermostVerification.Purpose.SIGNUP, verification_token)
    now = timezone.now()
    username = verification.mattermost_username
    mm_user_id = verification.mattermost_user_id
    try:
        with photos.stored(photo) as photo_key, transaction.atomic():
            _consume_code(verification, now)
            previous = selectors.get_user_by_mattermost_including_deleted(mm_user_id, username)
            if previous is not None and previous.deleted_at is None:
                raise ApiError("ALREADY_REGISTERED", "이미 가입한 Mattermost 계정입니다.", 409)
            previous_id = previous.pk if previous is not None else None
            if selectors.exists_other_user_with_mattermost_username(username, previous_id):
                raise ApiError("ALREADY_REGISTERED", "이미 가입한 Mattermost 계정입니다.", 409)
            if selectors.exists_other_user_with_login_id(login_id, previous_id):
                raise ApiError("LOGIN_ID_TAKEN", "이미 사용 중인 아이디입니다.", 409)
            user = previous if previous is not None else User(mattermost_username=username)
            user.mattermost_username = username
            if mm_user_id:
                user.mattermost_user_id = mm_user_id
            user.login_id = login_id
            user.nickname = None
            user.deleted_at = None
            user.mattermost_verified_at = now
            user.privacy_consented_at = now
            user.failed_login_count = 0
            user.locked_until = None
            user.session_id = uuid.uuid4()
            user.set_password(password)
            user.save()
            if previous is not None:
                RecruitmentPost.objects.filter(author_id=user.pk).update(updated_at=now)
            profile_services.create_for_signup(user, affiliation, photo_key)
            session = _issue_session(user, user.session_id)
    except IntegrityError as error:
        raise _conflict_from_integrity_error(error) from error
    return user, session


def _conflict_from_integrity_error(error):
    message = str(error)
    if "login_id" in message:
        return ApiError("LOGIN_ID_TAKEN", "이미 사용 중인 아이디입니다.", 409)
    return ApiError("ALREADY_REGISTERED", "이미 가입한 Mattermost 계정입니다.", 409)


def log_in(*, login_id, password):
    user = selectors.get_active_user_by_login_id(login_id)
    if user is None:
        raise ApiError("INVALID_CREDENTIALS", "아이디 또는 비밀번호가 맞지 않습니다.", 401)
    now = timezone.now()
    if user.locked_until is not None and user.locked_until > now:
        raise ApiError("TOO_MANY_ATTEMPTS", "로그인을 여러 번 틀려 잠시 차단되었습니다. 잠시 후 다시 시도해 주세요.", 429)
    if not user.check_password(password):
        _record_failed_login(user.pk, now)
        raise ApiError("INVALID_CREDENTIALS", "아이디 또는 비밀번호가 맞지 않습니다.", 401)
    session_id = uuid.uuid4()
    with transaction.atomic():
        User.objects.filter(pk=user.pk).update(
            failed_login_count=0, locked_until=None, session_id=session_id, updated_at=now
        )
        _revoke_all_tokens(user.pk, now)
        return user, _issue_session(user, session_id)


def _record_failed_login(user_id, now):
    reaches_limit = Q(failed_login_count__gte=MAX_LOGIN_FAILURES - 1)
    lock_until = Value(now + timedelta(seconds=LOGIN_LOCK_SECONDS), output_field=DateTimeField())
    User.objects.filter(pk=user_id).update(
        failed_login_count=Case(When(reaches_limit, then=Value(0)), default=F("failed_login_count") + 1),
        locked_until=Case(
            When(reaches_limit, then=lock_until),
            default=F("locked_until"),
            output_field=DateTimeField(null=True),
        ),
        updated_at=now,
    )


def rotate_refresh_token(raw):
    if not raw:
        raise ApiError("REFRESH_INVALID", "다시 로그인해 주세요.", 401)
    now = timezone.now()
    token_hash = hash_refresh_token(raw)
    replaced = False
    with transaction.atomic():
        rotated = RefreshToken.objects.filter(
            token_hash=token_hash, revoked_at__isnull=True, expires_at__gt=now
        ).update(revoked_at=now)
        token = selectors.get_refresh_token(token_hash)
        if token is not None:
            user = selectors.get_active_user(token.user_id)
            replaced = user is not None and user.session_id != token.session_id
            if rotated and user is not None and not replaced:
                return _issue_session(user, token.session_id)
            if token.revoked_at is not None and not replaced:
                _revoke_all_tokens(token.user_id, now)
    if replaced:
        raise ApiError("SESSION_REPLACED", "다른 곳에서 로그인해 로그아웃되었습니다.", 401)
    raise ApiError("REFRESH_INVALID", "다시 로그인해 주세요.", 401)


def log_out(raw):
    if not raw:
        return
    RefreshToken.objects.filter(token_hash=hash_refresh_token(raw), revoked_at__isnull=True).update(
        revoked_at=timezone.now()
    )


def reset_password(*, verification_token, new_password):
    verification = _check_verified_token(MattermostVerification.Purpose.PASSWORD_RESET, verification_token)
    now = timezone.now()
    with transaction.atomic():
        _consume_code(verification, now)
        user = selectors.get_active_user_by_mattermost(
            verification.mattermost_user_id, verification.mattermost_username
        )
        if user is None:
            raise ApiError("ACCOUNT_NOT_FOUND", "가입한 계정이 없습니다.", 400)
        update_fields = ["password", "failed_login_count", "locked_until", "session_id", "updated_at"]
        if verification.mattermost_user_id and user.mattermost_user_id is None:
            user.mattermost_user_id = verification.mattermost_user_id
            update_fields.append("mattermost_user_id")
        if (
            verification.mattermost_username
            and user.mattermost_username != verification.mattermost_username
            and not selectors.exists_other_user_with_mattermost_username(verification.mattermost_username, user.pk)
        ):
            user.mattermost_username = verification.mattermost_username
            update_fields.append("mattermost_username")
        user.set_password(new_password)
        user.failed_login_count = 0
        user.locked_until = None
        user.session_id = uuid.uuid4()
        user.updated_at = now
        user.save(update_fields=update_fields)
        _revoke_all_tokens(user.pk, now)


def change_nickname(user, nickname):
    if user.nickname == nickname:
        return
    if selectors.is_mattermost_username_of_other(nickname, user.pk):
        raise ApiError("NICKNAME_TAKEN", "이미 사용 중인 닉네임입니다.", 409)
    user.nickname = nickname
    try:
        with transaction.atomic():
            user.save(update_fields=["nickname", "updated_at"])
    except IntegrityError as error:
        raise ApiError("NICKNAME_TAKEN", "이미 사용 중인 닉네임입니다.", 409) from error
    now = timezone.now()
    profile_services.mark_updated(user.pk, now)
    RecruitmentPost.objects.filter(author_id=user.pk).update(updated_at=now)


def use_nickname_change(user_id, nickname):
    with transaction.atomic():
        user = User.objects.select_for_update(no_key=True).get(pk=user_id)
        if user.nickname == nickname:
            return user
        if user.nickname is not None:
            if user.nickname_change_count >= NICKNAME_CHANGE_LIMIT:
                raise ApiError("NICKNAME_CHANGES_USED_UP", "닉네임을 바꿀 기회를 모두 썼습니다.", 409)
            user.nickname_change_count += 1
            user.save(update_fields=["nickname_change_count"])
        change_nickname(user, nickname)
    return user


def withdraw(user, password):
    if not user.check_password(password):
        raise ApiError("INVALID_CREDENTIALS", "비밀번호가 맞지 않습니다.", 400)
    now = timezone.now()
    with transaction.atomic():
        profile_services.remove_photo(user.pk)
        github_services.unlink(user)
        user.delete()
        _revoke_all_tokens(user.pk, now)
        RecruitmentPost.objects.filter(author_id=user.pk).update(updated_at=now)
