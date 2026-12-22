import logging
import secrets
from datetime import timedelta

from django.core import signing
from django.db import IntegrityError, transaction
from django.utils import timezone

from common.exceptions import ApiError
from github_data import airflow, crypto, oauth
from github_data.models import GithubAccount, GithubAuthorization, GithubRepository
from profiles.models import Profile

AUTHORIZATION_LIFETIME = timedelta(minutes=30)
STATE_MAX_AGE_SECONDS = 10 * 60
STATE_SALT = "github_data.oauth"

logger = logging.getLogger(__name__)


def start_authorization(user):
    _require_configured()
    GithubAuthorization.objects.filter(expires_at__lte=timezone.now()).delete()
    state = signing.dumps({"user_id": str(user.pk), "nonce": secrets.token_urlsafe(16)}, salt=STATE_SALT)
    return oauth.authorize_url(state)


def authorize(user, code, state):
    _require_configured()
    _check_state(user, state)
    try:
        token = oauth.exchange_code(code)
        github_user = oauth.fetch_viewer(token)
    except oauth.OAuthRejected as error:
        logger.warning("github authorization rejected: %s", error)
        raise _authorization_failed() from error
    except oauth.OAuthUnavailable as error:
        raise ApiError("GITHUB_UNAVAILABLE", "GitHub 확인에 실패했습니다. 잠시 뒤 다시 시도해 주세요.", 503) from error
    if _is_taken(user, github_user["github_user_id"]):
        raise _already_linked()
    GithubAuthorization.objects.update_or_create(
        user=user,
        defaults={
            **github_user,
            "access_token_encrypted": crypto.encrypt(token),
            "expires_at": timezone.now() + AUTHORIZATION_LIFETIME,
        },
    )


def confirm_authorization(user):
    with transaction.atomic():
        pending = (
            GithubAuthorization.objects.select_for_update()
            .filter(user=user, expires_at__gt=timezone.now())
            .first()
        )
        if pending is None:
            raise ApiError("GITHUB_AUTHORIZATION_REQUIRED", "GitHub 인증을 다시 해 주세요.", 400)
        account = GithubAccount.objects.filter(user=user).first()
        replaced_token = None
        if account is not None and account.github_user_id != pending.github_user_id:
            replaced_token = account.access_token_encrypted
        _save_link(user, pending.login, pending.github_user_id, pending.access_token_encrypted)
        pending.delete()
        _revoke_after_commit(replaced_token)


def disconnect(user):
    if not unlink(user):
        raise ApiError("NOT_FOUND", "연동한 GitHub 계정이 없습니다.", 404)


def unlink(user):
    now = timezone.now()
    with transaction.atomic():
        Profile.objects.select_for_update(no_key=True).filter(user=user).first()
        pending = GithubAuthorization.objects.select_for_update().filter(user=user).first()
        account = GithubAccount.objects.select_for_update().filter(user=user).first()
        if account is not None:
            _revoke_after_commit(account.access_token_encrypted)
            GithubAccount.objects.filter(pk=account.pk).update(
                github_user_id=None, access_token_encrypted=None, deleted_at=now, updated_at=now
            )
            Profile.objects.filter(user=user).update(updated_at=now)
            GithubRepository.objects.filter(github_account=account).delete()
        if pending is not None:
            same_as_linked = account is not None and account.github_user_id == pending.github_user_id
            if not same_as_linked and not _is_taken(user, pending.github_user_id):
                _revoke_after_commit(pending.access_token_encrypted)
            pending.delete()
    return account is not None


def _require_configured():
    if not oauth.is_configured():
        raise ApiError("GITHUB_UNAVAILABLE", "GitHub 인증이 설정되지 않았습니다.", 503)


def _check_state(user, state):
    try:
        payload = signing.loads(state, salt=STATE_SALT, max_age=STATE_MAX_AGE_SECONDS)
    except signing.BadSignature as error:
        raise _authorization_failed() from error
    if payload.get("user_id") != str(user.pk):
        raise _authorization_failed()


def _revoke_after_commit(encrypted_token):
    if encrypted_token:
        transaction.on_commit(lambda: oauth.revoke_grant(crypto.decrypt(encrypted_token)), robust=True)


def _save_link(user, login, github_user_id, access_token_encrypted):
    now = timezone.now()
    try:
        with transaction.atomic():
            Profile.objects.filter(user=user).update(updated_at=now)
            account = GithubAccount.all_objects.filter(user=user).first() or GithubAccount(user=user)
            if not _is_same_account(account, login, github_user_id):
                account.last_synced_at = None
                if not account._state.adding:
                    GithubRepository.objects.filter(github_account=account).delete()
            if _is_taken(user, github_user_id):
                raise _already_linked()
            account.login = login
            account.github_user_id = github_user_id
            account.access_token_encrypted = access_token_encrypted
            account.consented_at = now
            account.deleted_at = None
            account.save()
            transaction.on_commit(lambda: airflow.request_collection(account.pk), robust=True)
    except IntegrityError as error:
        raise _already_linked() from error


def _is_same_account(account, login, github_user_id):
    if account._state.adding or account.deleted_at is not None:
        return False
    if account.github_user_id is not None:
        return account.github_user_id == github_user_id
    return account.login.lower() == login.lower()


def _is_taken(user, github_user_id):
    return GithubAccount.all_objects.filter(github_user_id=github_user_id).exclude(user=user).exists()


def _already_linked():
    return ApiError("GITHUB_ALREADY_LINKED", "이미 다른 사용자가 연결한 GitHub 계정입니다.", 409)


def _authorization_failed():
    return ApiError("GITHUB_AUTHORIZATION_REQUIRED", "GitHub 인증에 실패했습니다. 다시 인증해 주세요.", 400)
