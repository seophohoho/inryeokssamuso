from rest_framework import serializers

from profiles import affiliations

GITHUB_LOGIN_PATTERN = r"^[A-Za-z0-9](?:[A-Za-z0-9]|-(?=[A-Za-z0-9])){0,38}$"


class AffiliationSerializer(serializers.Serializer):
    campus = serializers.ChoiceField(choices=affiliations.campus_codes(), allow_null=True, required=False)
    cohort = serializers.ChoiceField(choices=affiliations.cohorts(), allow_null=True, required=False)
    class_no = serializers.ChoiceField(choices=affiliations.classes(), allow_null=True, required=False)


class OnboardingSerializer(AffiliationSerializer):
    github_login = serializers.RegexField(GITHUB_LOGIN_PATTERN, allow_null=True, required=False)
    github_consent = serializers.BooleanField(required=False, default=False, write_only=True)
    technology_ids = serializers.ListField(child=serializers.UUIDField(), required=False)

    def validate(self, attrs):
        if attrs.get("github_login") and not attrs.get("github_consent"):
            raise serializers.ValidationError({"github_consent": ["GitHub 공개 활동 수집에 동의해야 합니다."]})
        return attrs

    def validate_technology_ids(self, value):
        return list(dict.fromkeys(value))
