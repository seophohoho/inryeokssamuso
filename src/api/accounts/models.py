from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.db import models
from django.db.models.functions import Now

from common.models import CreatedModel, SoftDeleteModel, SoftDeleteQuerySet, UpdatedModel, UUIDModel


class UserManager(BaseUserManager.from_queryset(SoftDeleteQuerySet)):
    def get_queryset(self):
        return super().get_queryset().filter(deleted_at__isnull=True)

    def create_superuser(self, login_id, password=None, **extra_fields):
        extra_fields.setdefault("mattermost_verified_at", Now())
        extra_fields.setdefault("privacy_consented_at", Now())
        extra_fields["is_staff"] = True
        user = self.model(login_id=login_id, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user


NICKNAME_MAX_LENGTH = 30
NICKNAME_CHANGE_LIMIT = 2
NAMELESS_NICKNAME = "이름 없음"


class User(UUIDModel, CreatedModel, UpdatedModel, SoftDeleteModel, AbstractBaseUser):
    login_id = models.CharField(max_length=50, unique=True)
    nickname = models.CharField(max_length=NICKNAME_MAX_LENGTH, unique=True, null=True, blank=True)
    nickname_change_count = models.SmallIntegerField(db_default=0)
    mattermost_user_id = models.CharField(max_length=26, unique=True, null=True, blank=True)
    mattermost_username = models.CharField(max_length=64, unique=True)
    mattermost_verified_at = models.DateTimeField()
    privacy_consented_at = models.DateTimeField()
    is_staff = models.BooleanField(db_default=False)
    failed_login_count = models.SmallIntegerField(db_default=0)
    locked_until = models.DateTimeField(null=True, blank=True)
    session_id = models.UUIDField(null=True, blank=True)

    objects = UserManager()
    all_objects = SoftDeleteQuerySet.as_manager()

    USERNAME_FIELD = "login_id"
    REQUIRED_FIELDS = ["nickname", "mattermost_username"]

    class Meta:
        db_table = "users"

    @property
    def is_active(self):
        return self.deleted_at is None

    @property
    def shown_nickname(self):
        return self.nickname or NAMELESS_NICKNAME

    def has_perm(self, perm, obj=None):
        return self.is_active and self.is_staff

    def has_module_perms(self, app_label):
        return self.is_active and self.is_staff


class RefreshToken(UUIDModel, CreatedModel):
    user = models.ForeignKey(User, models.PROTECT, related_name="refresh_tokens")
    session_id = models.UUIDField(null=True, blank=True)
    token_hash = models.CharField(max_length=128, unique=True)
    expires_at = models.DateTimeField()
    revoked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "refresh_tokens"


class MattermostVerification(UUIDModel, CreatedModel):
    class Purpose(models.TextChoices):
        SIGNUP = "SIGNUP"
        PASSWORD_RESET = "PASSWORD_RESET"

    mattermost_user_id = models.CharField(max_length=26, null=True, blank=True)
    mattermost_username = models.CharField(max_length=64, null=True, blank=True)
    code_hash = models.CharField(max_length=128, db_index=True)
    session_token_hash = models.CharField(max_length=128, unique=True, null=True, blank=True)
    purpose = models.CharField(max_length=20, choices=Purpose.choices)
    expires_at = models.DateTimeField()
    verified_at = models.DateTimeField(null=True, blank=True)
    consumed_at = models.DateTimeField(null=True, blank=True)
    attempt_count = models.SmallIntegerField(db_default=0)

    class Meta:
        db_table = "mattermost_verifications"
