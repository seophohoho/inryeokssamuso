from django.db import IntegrityError, transaction
from django.utils import timezone

from common.exceptions import ApiError
from github_data import airflow
from github_data.models import GithubAccount, GithubRepository
from profiles.models import Profile


def link_account(user, github_user):
    _save_link(user, github_user["login"], github_user["github_user_id"])


def connect(user, login):
    _save_link(user, login, None)


def disconnect(user):
    if not unlink(user):
        raise ApiError("NOT_FOUND", "연동한 GitHub 계정이 없습니다.", 404)


def unlink(user):
    now = timezone.now()
    with transaction.atomic():
        disconnected = GithubAccount.objects.filter(user=user).update(
            github_user_id=None, deleted_at=now, updated_at=now
        )
        if disconnected:
            Profile.objects.filter(user=user).update(updated_at=now)
            GithubRepository.objects.filter(github_account__user=user).delete()
    return bool(disconnected)


def _save_link(user, login, github_user_id):
    now = timezone.now()
    try:
        with transaction.atomic():
            Profile.objects.filter(user=user).update(updated_at=now)
            account = GithubAccount.all_objects.filter(user=user).first() or GithubAccount(user=user)
            if _is_same_account(account, login, github_user_id):
                github_user_id = github_user_id or account.github_user_id
            else:
                account.last_synced_at = None
                if not account._state.adding:
                    GithubRepository.objects.filter(github_account=account).delete()
            if github_user_id is not None and _is_taken(user, github_user_id):
                raise _already_linked()
            account.login = login
            account.github_user_id = github_user_id
            account.consented_at = now
            account.deleted_at = None
            account.save()
            transaction.on_commit(lambda: airflow.request_collection(account.pk), robust=True)
    except IntegrityError as error:
        raise _already_linked() from error


def _is_same_account(account, login, github_user_id):
    if account._state.adding or account.deleted_at is not None:
        return False
    if github_user_id is not None and account.github_user_id is not None:
        return account.github_user_id == github_user_id
    return account.login.lower() == login.lower()


def _is_taken(user, github_user_id):
    return GithubAccount.all_objects.filter(github_user_id=github_user_id).exclude(user=user).exists()


def _already_linked():
    return ApiError("GITHUB_ALREADY_LINKED", "이미 다른 사용자가 연결한 GitHub 계정입니다.", 409)
