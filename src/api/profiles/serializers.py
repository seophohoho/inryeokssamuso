from django.core.validators import URLValidator
from rest_framework import serializers

from profiles import affiliations, choices, photos
from profiles.choices import GITHUB_CONNECT, GITHUB_DISCONNECT
from profiles.models import Profile, ProfileProject

INTRODUCTION_MAX_LENGTH = 1000
PROJECT_DESCRIPTION_MAX_LENGTH = 2000
TAG_MAX_LENGTH = 50
TAG_MAX_COUNT = 10


def _without_duplicates(values):
    return list(dict.fromkeys(values))


class PhotoField(serializers.Field):
    def to_internal_value(self, data):
        try:
            return photos.to_webp(data)
        except photos.InvalidPhoto as error:
            raise serializers.ValidationError("사진을 읽을 수 없습니다. 다른 사진을 골라 주세요.") from error


class AffiliationSerializer(serializers.Serializer):
    campus = serializers.ChoiceField(choices=affiliations.campus_codes(), allow_null=True, required=False)
    cohort = serializers.ChoiceField(choices=affiliations.cohorts(), allow_null=True, required=False)
    class_no = serializers.ChoiceField(choices=affiliations.classes(), allow_null=True, required=False)


class GithubConsentSerializer(serializers.Serializer):
    github = serializers.ChoiceField(choices=[GITHUB_CONNECT], required=False)
    github_consent = serializers.BooleanField(required=False, default=False, write_only=True)

    def validate(self, attrs):
        if attrs.get("github") == GITHUB_CONNECT and not attrs.get("github_consent"):
            raise serializers.ValidationError({"github_consent": ["GitHub 공개 활동 수집에 동의해야 합니다."]})
        return attrs


class OnboardingSerializer(GithubConsentSerializer, AffiliationSerializer):
    technology_ids = serializers.ListField(child=serializers.UUIDField(), required=False)
    desired_roles = serializers.ListField(
        child=serializers.ChoiceField(choices=choices.roles()), max_length=TAG_MAX_COUNT, required=False
    )
    interest_domains = serializers.ListField(
        child=serializers.ChoiceField(choices=choices.interest_domains()), max_length=TAG_MAX_COUNT, required=False
    )

    def validate_technology_ids(self, value):
        return _without_duplicates(value)

    def validate_desired_roles(self, value):
        return _without_duplicates(value)

    def validate_interest_domains(self, value):
        return _without_duplicates(value)


class TagListField(serializers.ListField):
    child = serializers.CharField(max_length=TAG_MAX_LENGTH)


class ProfileSerializer(AffiliationSerializer):
    introduction = serializers.CharField(max_length=INTRODUCTION_MAX_LENGTH, allow_null=True, allow_blank=True)
    participation_status = serializers.ChoiceField(choices=Profile.ParticipationStatus.choices)
    desired_roles = TagListField(max_length=TAG_MAX_COUNT)
    interest_domains = TagListField(max_length=TAG_MAX_COUNT)
    technology_ids = serializers.ListField(child=serializers.UUIDField())

    def validate_introduction(self, value):
        return value or None

    def validate_desired_roles(self, value):
        return _without_duplicates(value)

    def validate_interest_domains(self, value):
        return _without_duplicates(value)

    def validate_technology_ids(self, value):
        return _without_duplicates(value)


class ProfileSaveSerializer(GithubConsentSerializer, ProfileSerializer):
    github = serializers.ChoiceField(choices=[GITHUB_CONNECT, GITHUB_DISCONNECT], required=False)
    photo = PhotoField(allow_null=True, required=False)


class ProjectSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=ProfileProject._meta.get_field("title").max_length)
    description = serializers.CharField(max_length=PROJECT_DESCRIPTION_MAX_LENGTH, allow_blank=True)
    role = serializers.CharField(
        max_length=ProfileProject._meta.get_field("role").max_length, allow_null=True, allow_blank=True, required=False
    )
    url = serializers.CharField(
        validators=[
            URLValidator(schemes=["http", "https"], message="http:// 또는 https://로 시작하는 주소를 입력해 주세요.")
        ],
        allow_null=True,
        allow_blank=True,
        required=False,
    )
    started_on = serializers.DateField(allow_null=True, required=False)
    ended_on = serializers.DateField(allow_null=True, required=False)

    def validate_role(self, value):
        return value or None

    def validate_url(self, value):
        return value or None

    def validate(self, attrs):
        started_on, ended_on = attrs.get("started_on"), attrs.get("ended_on")
        if started_on and ended_on and ended_on < started_on:
            raise serializers.ValidationError({"ended_on": ["시작일보다 빠릅니다."]})
        return attrs
