import re

from rest_framework import serializers

from accounts.models import NICKNAME_MAX_LENGTH
from profiles.serializers import AffiliationSerializer, PhotoField

USERNAME_PATTERN = re.compile(r"^[a-z0-9._-]{1,64}$")


def normalize_username(raw):
    return raw.strip().removeprefix("@").lower()


class UsernameField(serializers.CharField):
    def __init__(self, **kwargs):
        super().__init__(max_length=65, **kwargs)

    def to_internal_value(self, data):
        value = normalize_username(super().to_internal_value(data))
        if not USERNAME_PATTERN.match(value):
            raise serializers.ValidationError("Mattermost 아이디 형식이 맞지 않습니다.")
        return value


class VerificationTokenField(serializers.CharField):
    def __init__(self, **kwargs):
        super().__init__(min_length=16, max_length=128, **kwargs)


class VerificationStatusRequestSerializer(serializers.Serializer):
    verification_token = VerificationTokenField()


class MattermostSlashCommandSerializer(serializers.Serializer):
    user_id = serializers.CharField(max_length=26, required=False, allow_blank=True, default="")
    user_name = UsernameField()
    text = serializers.CharField(required=False, allow_blank=True, default="")


class AccountCreateSerializer(AffiliationSerializer):
    verification_token = VerificationTokenField()
    login_id = serializers.RegexField(r"^[A-Za-z0-9_]{4,50}$")
    password = serializers.CharField(min_length=8, max_length=128, trim_whitespace=False)
    privacy_consent = serializers.BooleanField()
    photo = PhotoField(allow_null=True, required=False)

    def validate_privacy_consent(self, value):
        if value is not True:
            raise serializers.ValidationError("개인정보 수집에 동의해야 가입할 수 있습니다.")
        return value


class SessionCreateSerializer(serializers.Serializer):
    login_id = serializers.CharField(max_length=50)
    password = serializers.CharField(max_length=128, trim_whitespace=False)


class PasswordResetSerializer(serializers.Serializer):
    verification_token = VerificationTokenField()
    new_password = serializers.CharField(min_length=8, max_length=128, trim_whitespace=False)


class NicknameSerializer(serializers.Serializer):
    nickname = serializers.CharField(max_length=NICKNAME_MAX_LENGTH)


class WithdrawalSerializer(serializers.Serializer):
    password = serializers.CharField(max_length=128, trim_whitespace=False)
