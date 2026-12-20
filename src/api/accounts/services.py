from dataclasses import dataclass
from datetime import timedelta

from django.conf import settings
from django.db import IntegrityError, transaction
from django.db.models import Case, DateTimeField, F, Q, Value, When
from django.utils import timezone

from accounts import selectors
from accounts.models import NICKNAME_MAX_LENGTH, MattermostVerification, RefreshToken, User
from accounts.tokens import (
    hash_refresh_token,
    hash_verification_code,
    issue_access_token,
    new_refresh_token,
    new_verification_code,
    same_hash,
)
from common.exceptions import ApiError
from github_data import services as github_services
from notifications import mattermost
from profiles import services as profile_services
from recruitment.models import RecruitmentPost

CODE_TTL_SECONDS = 300
CODE_RESEND_SECONDS = 60
MAX_CODE_ATTEMPTS = 5
MAX_LOGIN_FAILURES = 5
LOGIN_LOCK_SECONDS = 300

PURPOSE_MESSAGES = {
    MattermostVerification.Purpose.SIGNUP: "가입 인증 코드",
    MattermostVerification.Purpose.PASSWORD_RESET: "비밀번호 재설정 인증 코드",
}


@dataclass(frozen=True)
class Session:
    access_token: str
    refresh_token: str


def request_signup_code(username):
    if selectors.get_active_user_by_username(username) is not None:
        raise ApiError("ALREADY_REGISTERED", "이미 가입한 Mattermost 계정입니다.", 409)
    return _issue_code(MattermostVerification.Purpose.SIGNUP, username)


def request_password_reset_code(username):
    if selectors.get_active_user_by_username(username) is None:
        raise ApiError("ACCOUNT_NOT_FOUND", "가입한 계정이 없습니다.", 400)
    return _issue_code(MattermostVerification.Purpose.PASSWORD_RESET, username)


def _issue_code(purpose, username):
    now = timezone.now()
    if selectors.has_code_requested_since(username, purpose, now - timedelta(seconds=CODE_RESEND_SECONDS)):
        raise ApiError("TOO_MANY_REQUESTS", "인증 코드를 잠시 후에 다시 요청해 주세요.", 429)
    code = new_verification_code()
    text = f"[인력싸무소] {PURPOSE_MESSAGES[purpose]}: {code} ({CODE_TTL_SECONDS // 60}분 안에 입력해 주세요)"
    with transaction.atomic():
        MattermostVerification.objects.create(
            mattermost_username=username,
            code_hash=hash_verification_code(purpose, username, code),
            purpose=purpose,
            expires_at=now + timedelta(seconds=CODE_TTL_SECONDS),
        )
        try:
            mattermost.send_direct_message(username, text)
        except mattermost.MattermostUserNotFound:
            raise ApiError("MATTERMOST_USER_NOT_FOUND", "Mattermost 계정을 찾을 수 없습니다.", 400)
        except mattermost.MattermostUnavailable:
            raise ApiError("MATTERMOST_UNAVAILABLE", "Mattermost에 연결할 수 없습니다.", 503)
    return {"expires_in": CODE_TTL_SECONDS, "resend_after": CODE_RESEND_SECONDS}


def _check_code(purpose, username, code):
    verification = selectors.get_latest_unconsumed_verification(username, purpose)
    if verification is None:
        raise ApiError("INVALID_CODE", "인증 코드가 맞지 않습니다.", 400)
    if verification.expires_at <= timezone.now():
        raise ApiError("CODE_EXPIRED", "인증 코드가 만료되었습니다.", 400)
    if verification.attempt_count >= MAX_CODE_ATTEMPTS:
        raise ApiError("TOO_MANY_ATTEMPTS", "인증 코드를 너무 많이 틀렸습니다. 코드를 다시 요청해 주세요.", 429)
    expected = hash_verification_code(purpose, username, code)
    if same_hash(verification.code_hash, expected):
        return verification
    MattermostVerification.objects.filter(
        pk=verification.pk, consumed_at__isnull=True, attempt_count__lt=MAX_CODE_ATTEMPTS
    ).update(attempt_count=F("attempt_count") + 1)
    verification.refresh_from_db(fields=["attempt_count"])
    if verification.attempt_count >= MAX_CODE_ATTEMPTS:
        raise ApiError("TOO_MANY_ATTEMPTS", "인증 코드를 너무 많이 틀렸습니다. 코드를 다시 요청해 주세요.", 429)
    raise ApiError("INVALID_CODE", "인증 코드가 맞지 않습니다.", 400)


def _consume_code(verification, now):
    consumed = MattermostVerification.objects.filter(pk=verification.pk, consumed_at__isnull=True).update(
        consumed_at=now
    )
    if consumed == 0:
        raise ApiError("INVALID_CODE", "인증 코드가 맞지 않습니다.", 400)


def _issue_session(user):
    raw = new_refresh_token()
    RefreshToken.objects.create(
        user=user,
        token_hash=hash_refresh_token(raw),
        expires_at=timezone.now() + timedelta(seconds=settings.AUTH_REFRESH_TOKEN_SECONDS),
    )
    return Session(access_token=issue_access_token(user.pk), refresh_token=raw)


def _revoke_all_tokens(user_id, now):
    RefreshToken.objects.filter(user_id=user_id, revoked_at__isnull=True).update(revoked_at=now)


def sign_up(*, username, code, login_id, password, affiliation):
    verification = _check_code(MattermostVerification.Purpose.SIGNUP, username, code)
    now = timezone.now()
    nickname = username[:NICKNAME_MAX_LENGTH]
    try:
        with transaction.atomic():
            _consume_code(verification, now)
            previous = selectors.get_user_by_username_including_deleted(username)
            if previous is not None and previous.deleted_at is None:
                raise ApiError("ALREADY_REGISTERED", "이미 가입한 Mattermost 계정입니다.", 409)
            previous_id = previous.pk if previous is not None else None
            if selectors.exists_other_user_with_login_id(login_id, previous_id):
                raise ApiError("LOGIN_ID_TAKEN", "이미 사용 중인 아이디입니다.", 409)
            if selectors.exists_other_user_with_nickname(nickname, previous_id):
                raise ApiError("NICKNAME_TAKEN", "이미 사용 중인 닉네임입니다.", 409)
            user = previous if previous is not None else User(mattermost_username=username)
            user.login_id = login_id
            user.nickname = nickname
            user.deleted_at = None
            user.mattermost_verified_at = now
            user.privacy_consented_at = now
            user.failed_login_count = 0
            user.locked_until = None
            user.set_password(password)
            user.save()
            if previous is not None:
                RecruitmentPost.objects.filter(author_id=user.pk).update(updated_at=now)
            profile_services.create_for_signup(user, affiliation)
            session = _issue_session(user)
    except IntegrityError as error:
        raise _conflict_from_integrity_error(error) from error
    return user, session


def _conflict_from_integrity_error(error):
    message = str(error)
    if "login_id" in message:
        return ApiError("LOGIN_ID_TAKEN", "이미 사용 중인 아이디입니다.", 409)
    if "nickname" in message:
        return ApiError("NICKNAME_TAKEN", "이미 사용 중인 닉네임입니다.", 409)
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
    User.objects.filter(pk=user.pk).update(failed_login_count=0, locked_until=None, updated_at=now)
    return user, _issue_session(user)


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
    with transaction.atomic():
        revoked = RefreshToken.objects.filter(
            token_hash=token_hash, revoked_at__isnull=True, expires_at__gt=now
        ).update(revoked_at=now)
        if revoked:
            user_id = selectors.get_refresh_token_owner(token_hash)
            user = selectors.get_active_user(user_id)
            if user is not None:
                return _issue_session(user)
            _revoke_all_tokens(user_id, now)
        else:
            reused_owner = selectors.get_refresh_token_owner_if_revoked(token_hash)
            if reused_owner is not None:
                _revoke_all_tokens(reused_owner, now)
    raise ApiError("REFRESH_INVALID", "다시 로그인해 주세요.", 401)


def log_out(raw):
    if not raw:
        return
    RefreshToken.objects.filter(token_hash=hash_refresh_token(raw), revoked_at__isnull=True).update(
        revoked_at=timezone.now()
    )


def reset_password(*, username, code, new_password):
    verification = _check_code(MattermostVerification.Purpose.PASSWORD_RESET, username, code)
    now = timezone.now()
    with transaction.atomic():
        _consume_code(verification, now)
        user = selectors.get_active_user_by_username(username)
        if user is None:
            raise ApiError("ACCOUNT_NOT_FOUND", "가입한 계정이 없습니다.", 400)
        user.set_password(new_password)
        user.failed_login_count = 0
        user.locked_until = None
        user.save(update_fields=["password", "failed_login_count", "locked_until"])
        _revoke_all_tokens(user.pk, now)


def change_nickname(user, nickname):
    if user.nickname == nickname:
        return
    user.nickname = nickname
    try:
        with transaction.atomic():
            user.save(update_fields=["nickname", "updated_at"])
    except IntegrityError as error:
        raise ApiError("NICKNAME_TAKEN", "이미 사용 중인 닉네임입니다.", 409) from error
    now = timezone.now()
    profile_services.mark_updated(user.pk, now)
    RecruitmentPost.objects.filter(author_id=user.pk).update(updated_at=now)


def withdraw(user, password):
    if not user.check_password(password):
        raise ApiError("INVALID_CREDENTIALS", "비밀번호가 맞지 않습니다.", 400)
    now = timezone.now()
    with transaction.atomic():
        github_services.unlink(user)
        user.delete()
        _revoke_all_tokens(user.pk, now)
        RecruitmentPost.objects.filter(author_id=user.pk).update(updated_at=now)
