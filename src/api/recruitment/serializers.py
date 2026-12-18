from django.core.validators import URLValidator
from rest_framework import serializers

from recruitment.models import RecruitmentPost

SORT_CHOICES = ("latest", "oldest", "relevance")
MAX_PAGE_SIZE = 100
MAX_RESULT_WINDOW = 10000
UNKNOWN_VALUE = {"invalid_choice": "알 수 없는 값입니다."}
KIND_MESSAGES = {**UNKNOWN_VALUE, "required": "종류를 골라 주세요.", "null": "종류를 골라 주세요."}
CONTEST_KINDS = (RecruitmentPost.Kind.CONTEST.value, RecruitmentPost.Kind.HACKATHON.value)
EXTERNAL_URL_MAX_LENGTH = 500
URL_MESSAGE = "http:// 또는 https://로 시작하는 주소를 입력해 주세요."


class PageSerializer(serializers.Serializer):
    page = serializers.IntegerField(required=False, min_value=1, default=1)
    size = serializers.IntegerField(required=False, min_value=1, max_value=MAX_PAGE_SIZE, default=20)

    def validate(self, attrs):
        if attrs["page"] * attrs["size"] > MAX_RESULT_WINDOW:
            raise serializers.ValidationError({"page": ["조회할 수 있는 범위를 넘었습니다."]})
        return attrs


class PostQuerySerializer(PageSerializer):
    keyword = serializers.CharField(required=False, allow_blank=True, max_length=100)
    technology_ids = serializers.CharField(required=False, allow_blank=True)
    role = serializers.CharField(required=False, allow_blank=True)
    status = serializers.ChoiceField(
        required=False,
        choices=RecruitmentPost.Status.choices,
        default=RecruitmentPost.Status.OPEN.value,
        error_messages=UNKNOWN_VALUE,
    )
    contest_id = serializers.UUIDField(required=False)
    sort = serializers.ChoiceField(
        required=False, choices=SORT_CHOICES, default="latest", error_messages=UNKNOWN_VALUE
    )

    def validate_technology_ids(self, value):
        field = serializers.UUIDField()
        try:
            return [field.to_internal_value(part.strip()) for part in value.split(",") if part.strip()]
        except serializers.ValidationError as error:
            raise serializers.ValidationError("UUID를 쉼표로 구분해 주세요.") from error


class MyPostQuerySerializer(PageSerializer):
    status = serializers.ChoiceField(
        required=False, choices=RecruitmentPost.Status.choices, error_messages=UNKNOWN_VALUE
    )


class PostInputSerializer(serializers.Serializer):
    kind = serializers.ChoiceField(choices=RecruitmentPost.Kind.choices, error_messages=KIND_MESSAGES)
    title = serializers.CharField(max_length=100)
    description = serializers.CharField(allow_blank=True)
    roles = serializers.ListField(child=serializers.CharField())
    technology_ids = serializers.ListField(child=serializers.UUIDField())
    contest_id = serializers.UUIDField(required=False, allow_null=True, default=None)
    external_url = serializers.CharField(
        max_length=EXTERNAL_URL_MAX_LENGTH,
        validators=[URLValidator(schemes=["http", "https"], message=URL_MESSAGE)],
        required=False,
        allow_null=True,
        allow_blank=True,
        default=None,
    )

    def validate_roles(self, value):
        return list(dict.fromkeys(value))

    def validate_technology_ids(self, value):
        return list(dict.fromkeys(value))

    def validate_contest_id(self, value):
        kind = self.initial_data.get("kind")
        if kind not in RecruitmentPost.Kind.values:
            return value
        if kind in CONTEST_KINDS and value is None and not str(self.initial_data.get("external_url") or "").strip():
            raise serializers.ValidationError("대회를 고르거나 주소를 적어 주세요.")
        if kind not in CONTEST_KINDS and value is not None:
            raise serializers.ValidationError("공모전과 해커톤 글에만 대회를 붙일 수 있습니다.")
        return value

    def validate_external_url(self, value):
        kind = self.initial_data.get("kind")
        if not value:
            return None
        if kind not in RecruitmentPost.Kind.values:
            return value
        if kind not in CONTEST_KINDS:
            raise serializers.ValidationError("공모전과 해커톤 글에만 대회 주소를 적을 수 있습니다.")
        if self.initial_data.get("contest_id") is not None:
            raise serializers.ValidationError("목록에서 대회를 골랐으면 주소는 비워 주세요.")
        return value


class PostStatusSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=RecruitmentPost.Status.choices, error_messages=UNKNOWN_VALUE)
