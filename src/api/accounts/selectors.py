from accounts.models import MattermostVerification, RefreshToken, User
from metaverse.models import Character
from profiles.models import Profile


def get_active_user(user_id):
    return User.objects.filter(pk=user_id).first()


def get_active_user_by_login_id(login_id):
    return User.objects.filter(login_id=login_id).first()


def get_active_user_by_username(username):
    return User.objects.filter(mattermost_username=username).first()


def get_user_by_username_including_deleted(username):
    return User.all_objects.filter(mattermost_username=username).first()


def exists_other_user_with_login_id(login_id, except_user_id=None):
    queryset = User.all_objects.filter(login_id=login_id)
    if except_user_id is not None:
        queryset = queryset.exclude(pk=except_user_id)
    return queryset.exists()


def exists_other_user_with_nickname(nickname, except_user_id=None):
    queryset = User.all_objects.filter(nickname=nickname)
    if except_user_id is not None:
        queryset = queryset.exclude(pk=except_user_id)
    return queryset.exists()


def has_code_requested_since(username, purpose, since):
    return MattermostVerification.objects.filter(
        mattermost_username=username, purpose=purpose, created_at__gt=since
    ).exists()


def get_latest_unconsumed_verification(username, purpose):
    return (
        MattermostVerification.objects.filter(
            mattermost_username=username, purpose=purpose, consumed_at__isnull=True
        )
        .order_by("-created_at")
        .first()
    )


def get_refresh_token_owner_if_revoked(token_hash):
    return (
        RefreshToken.objects.filter(token_hash=token_hash, revoked_at__isnull=False)
        .values_list("user_id", flat=True)
        .first()
    )


def get_refresh_token_owner(token_hash):
    return RefreshToken.objects.filter(token_hash=token_hash).values_list("user_id", flat=True).first()


def get_me(user):
    onboarded = list(Profile.objects.filter(user_id=user.pk).values_list("onboarded_at", flat=True))
    return {
        "user_id": str(user.pk),
        "login_id": user.login_id,
        "nickname": user.nickname,
        "mattermost_username": user.mattermost_username,
        "is_staff": user.is_staff,
        "has_profile": bool(onboarded),
        "needs_onboarding": bool(onboarded) and onboarded[0] is None,
        "has_character": Character.objects.filter(user_id=user.pk).exists(),
    }
