from rest_framework import serializers

from profiles import affiliations
from profiles.models import Profile

SORT_CHOICES = ("latest", "relevance")
MAX_PAGE_SIZE = 100
MAX_RESULT_WINDOW = 10000


class StudentQuerySerializer(serializers.Serializer):
    keyword = serializers.CharField(required=False, allow_blank=True, max_length=100)
    technology_ids = serializers.CharField(required=False, allow_blank=True)
    participation_status = serializers.ChoiceField(required=False, choices=Profile.ParticipationStatus.choices)
    desired_role = serializers.CharField(required=False, allow_blank=True, max_length=100)
    interest_domain = serializers.CharField(required=False, allow_blank=True, max_length=100)
    campus = serializers.ChoiceField(required=False, choices=affiliations.campus_codes())
    cohort = serializers.ChoiceField(required=False, choices=affiliations.cohorts())
    class_no = serializers.ChoiceField(required=False, choices=affiliations.classes())
    sort = serializers.ChoiceField(required=False, choices=SORT_CHOICES)
    page = serializers.IntegerField(required=False, min_value=1, default=1)
    size = serializers.IntegerField(required=False, min_value=1, max_value=MAX_PAGE_SIZE, default=20)

    def validate_technology_ids(self, value):
        field = serializers.UUIDField()
        try:
            return [field.to_internal_value(part.strip()) for part in value.split(",") if part.strip()]
        except serializers.ValidationError:
            raise serializers.ValidationError("UUID를 쉼표로 구분해 주세요.")

    def validate(self, attrs):
        if attrs["page"] * attrs["size"] > MAX_RESULT_WINDOW:
            raise serializers.ValidationError({"page": ["조회할 수 있는 범위를 넘었습니다."]})
        return attrs
