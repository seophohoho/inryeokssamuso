from django.db import IntegrityError, transaction
from django.utils import timezone

from common.exceptions import ApiError
from github_data.models import GithubAccount


def link_account(user, github_user):
    now = timezone.now()
    try:
        with transaction.atomic():
            taken = (
                GithubAccount.all_objects.filter(github_user_id=github_user["github_user_id"])
                .exclude(user_id=user.pk)
                .exists()
            )
            if taken:
                raise ApiError("GITHUB_ALREADY_LINKED", "이미 다른 사용자가 연결한 GitHub 계정입니다.", 409)
            GithubAccount.all_objects.update_or_create(
                user=user,
                defaults={
                    "login": github_user["login"],
                    "github_user_id": github_user["github_user_id"],
                    "consented_at": now,
                    "deleted_at": None,
                },
            )
    except IntegrityError as error:
        raise ApiError("GITHUB_ALREADY_LINKED", "이미 다른 사용자가 연결한 GitHub 계정입니다.", 409) from error
