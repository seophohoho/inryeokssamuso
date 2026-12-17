from rest_framework import serializers

from profiles.serializers import GITHUB_LOGIN_PATTERN


class GithubLinkSerializer(serializers.Serializer):
    login = serializers.RegexField(GITHUB_LOGIN_PATTERN)
    consent = serializers.BooleanField(required=False, default=False)
