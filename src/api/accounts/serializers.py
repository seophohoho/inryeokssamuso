import re

from rest_framework import serializers

WITHDRAWN_NICKNAME = "탈퇴한 사용자"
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


class CodeRequestSerializer(serializers.Serializer):
    mattermost_username = UsernameField()


class AccountCreateSerializer(serializers.Serializer):
    mattermost_username = UsernameField()
    code = serializers.RegexField(r"^\d{6}$")
    login_id = serializers.RegexField(r"^[A-Za-z0-9_]{4,50}$")
    password = serializers.CharField(min_length=8, max_length=128, trim_whitespace=False)
    nickname = serializers.CharField(min_length=2, max_length=30)
    privacy_consent = serializers.BooleanField()

    def validate_nickname(self, value):
        if value == WITHDRAWN_NICKNAME:
            raise serializers.ValidationError("사용할 수 없는 닉네임입니다.")
        return value

    def validate_privacy_consent(self, value):
        if value is not True:
            raise serializers.ValidationError("개인정보 수집에 동의해야 가입할 수 있습니다.")
        return value


class SessionCreateSerializer(serializers.Serializer):
    login_id = serializers.CharField(max_length=50)
    password = serializers.CharField(max_length=128, trim_whitespace=False)


class PasswordResetSerializer(serializers.Serializer):
    mattermost_username = UsernameField()
    code = serializers.RegexField(r"^\d{6}$")
    new_password = serializers.CharField(min_length=8, max_length=128, trim_whitespace=False)


class WithdrawalSerializer(serializers.Serializer):
    password = serializers.CharField(max_length=128, trim_whitespace=False)
