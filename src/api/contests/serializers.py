from rest_framework import serializers

from contests.models import Contest

SORT_CHOICES = ("latest", "deadline")
MAX_PAGE_SIZE = 100


class ContestQuerySerializer(serializers.Serializer):
    keyword = serializers.CharField(required=False, allow_blank=True, max_length=100)
    kind = serializers.ChoiceField(required=False, choices=Contest.Kind.choices)
    technology_ids = serializers.CharField(required=False, allow_blank=True)
    dev_only = serializers.BooleanField(required=False, default=True)
    open_only = serializers.BooleanField(required=False, default=False)
    sort = serializers.ChoiceField(required=False, choices=SORT_CHOICES, default="latest")
    page = serializers.IntegerField(required=False, min_value=1, default=1)
    size = serializers.IntegerField(required=False, min_value=1, max_value=MAX_PAGE_SIZE, default=20)

    def validate_technology_ids(self, value):
        ids = []
        for part in value.split(","):
            part = part.strip()
            if not part:
                continue
            field = serializers.UUIDField()
            try:
                ids.append(field.to_internal_value(part))
            except serializers.ValidationError:
                raise serializers.ValidationError("UUID를 쉼표로 구분해 주세요.")
        return ids


class TechnologySerializer(serializers.Serializer):
    id = serializers.UUIDField()
    name = serializers.CharField()


class ContestSummarySerializer(serializers.ModelSerializer):
    technologies = serializers.SerializerMethodField()

    class Meta:
        model = Contest
        fields = [
            "id",
            "source_title",
            "kind",
            "summary",
            "organizer",
            "apply_starts_on",
            "apply_ends_on",
            "technologies",
            "source_published_at",
        ]

    def get_technologies(self, contest):
        return _technologies(contest)


class ContestDetailSerializer(serializers.ModelSerializer):
    technologies = serializers.SerializerMethodField()

    class Meta:
        model = Contest
        fields = [
            "id",
            "source_title",
            "source_url",
            "source_category",
            "source_description",
            "source_published_at",
            "kind",
            "is_dev_related",
            "summary",
            "organizer",
            "apply_starts_on",
            "apply_ends_on",
            "eligibility",
            "technologies",
        ]

    def get_technologies(self, contest):
        return _technologies(contest)


def _technologies(contest):
    items = sorted(
        (link.technology for link in contest.contest_technologies.all()),
        key=lambda technology: technology.name,
    )
    return TechnologySerializer(items, many=True).data
