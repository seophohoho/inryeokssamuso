from rest_framework import serializers

from recommendations.models import RecommendationRequest

MAX_SIZE = 20
DEFAULT_SIZE = 5


class ConditionsSerializer(serializers.Serializer):
    roles = serializers.ListField(child=serializers.CharField(max_length=50), required=False, default=list, max_length=20)
    technology_ids = serializers.ListField(child=serializers.UUIDField(), required=False, default=list, max_length=30)


class RecommendationInputSerializer(serializers.Serializer):
    kind = serializers.ChoiceField(choices=RecommendationRequest.Kind.choices)
    post_id = serializers.UUIDField(required=False, allow_null=True, default=None)
    conditions = ConditionsSerializer(required=False)
    include_similar = serializers.BooleanField(required=False, default=False)
    size = serializers.IntegerField(required=False, min_value=1, max_value=MAX_SIZE, default=DEFAULT_SIZE)

    def validate(self, attrs):
        if attrs["kind"] == RecommendationRequest.Kind.TEAMMATE:
            if "conditions" not in attrs:
                raise serializers.ValidationError({"conditions": ["이 항목은 필수입니다."]})
            conditions = attrs["conditions"]
            if not (conditions["roles"] or conditions["technology_ids"] or attrs["post_id"]):
                raise serializers.ValidationError({"conditions": ["역할이나 기술을 고르거나 모집글을 지정해 주세요."]})
        return attrs
