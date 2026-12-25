from accounts.models import NICKNAME_CHANGE_LIMIT, MattermostVerification, RefreshToken, User
from metaverse.models import Character
from profiles.models import Profile


def get_active_user(user_id):
    return User.objects.filter(pk=user_id).first()


def get_active_user_by_login_id(login_id):
    return User.objects.filter(login_id=login_id).first()


def get_active_user_by_username(username):
    return User.objects.filter(mattermost_username=username).first()


def get_active_user_by_mattermost(mattermost_user_id, username):
    if mattermost_user_id:
        user = User.objects.filter(mattermost_user_id=mattermost_user_id).first()
        if user is not None:
            return user
    return User.objects.filter(mattermost_username=username).first()


def get_user_by_username_including_deleted(username):
    return User.all_objects.filter(mattermost_username=username).first()


def get_user_by_mattermost_including_deleted(mattermost_user_id, username):
    if mattermost_user_id:
        user = User.all_objects.filter(mattermost_user_id=mattermost_user_id).first()
        if user is not None:
            return user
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


def is_nickname_available(nickname, user_id):
    return not (
        exists_other_user_with_nickname(nickname, user_id) or is_mattermost_username_of_other(nickname, user_id)
    )


def is_mattermost_username_of_other(nickname, user_id):
    return User.all_objects.filter(mattermost_username__iexact=nickname).exclude(pk=user_id).exists()


def exists_other_user_with_mattermost_username(username, except_user_id=None):
    queryset = User.all_objects.filter(mattermost_username=username)
    if except_user_id is not None:
        queryset = queryset.exclude(pk=except_user_id)
    return queryset.exists()


def exists_active_verification_code(code_hash, now):
    return MattermostVerification.objects.filter(
        code_hash=code_hash, verified_at__isnull=True, consumed_at__isnull=True, expires_at__gt=now
    ).exists()


def get_pending_verification_by_code_hash(code_hash):
    return (
        MattermostVerification.objects.filter(
            code_hash=code_hash, verified_at__isnull=True, consumed_at__isnull=True
        )
        .order_by("-created_at")
        .first()
    )


def get_verification_by_session_token_hash(token_hash):
    return MattermostVerification.objects.filter(session_token_hash=token_hash).first()


def get_refresh_token_owner_if_revoked(token_hash):
    return (
        RefreshToken.objects.filter(token_hash=token_hash, revoked_at__isnull=False)
        .values_list("user_id", flat=True)
        .first()
    )


def get_refresh_token_owner(token_hash):
    return RefreshToken.objects.filter(token_hash=token_hash).values_list("user_id", flat=True).first()


def get_nickname_changes_left(user):
    return max(0, NICKNAME_CHANGE_LIMIT - user.nickname_change_count)


def get_me(user):
    onboarded = list(Profile.objects.filter(user_id=user.pk).values_list("onboarded_at", flat=True))
    return {
        "user_id": str(user.pk),
        "login_id": user.login_id,
        "nickname": user.nickname,
        "nickname_changes_left": get_nickname_changes_left(user),
        "nickname_change_limit": NICKNAME_CHANGE_LIMIT,
        "mattermost_username": user.mattermost_username,
        "is_staff": user.is_staff,
        "has_profile": bool(onboarded),
        "needs_onboarding": bool(onboarded) and onboarded[0] is None,
        "has_character": Character.objects.filter(user_id=user.pk).exists(),
    }
