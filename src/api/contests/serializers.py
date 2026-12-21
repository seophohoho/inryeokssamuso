from rest_framework import serializers

from contests.models import Contest

ELIGIBILITY_CHOICES = ("누구나", "일반인", "대학생", "대학원생", "고등학생", "중학생", "청소년", "기타")
FIELD_CHOICES = ("웹", "모바일", "AI/데이터", "게임", "기타")
REGION_CHOICES = (
    "전국", "서울", "부산", "대구", "인천", "광주", "대전", "울산", "세종",
    "경기", "강원", "충북", "충남", "전북", "전남", "경북", "경남", "제주",
)
SORT_CHOICES = ("latest", "deadline")
MAX_PAGE_SIZE = 100
MAX_RESULT_WINDOW = 10000


class ContestQuerySerializer(serializers.Serializer):
    keyword = serializers.CharField(required=False, allow_blank=True, max_length=100)
    kind = serializers.ChoiceField(required=False, choices=Contest.Kind.choices)
    technology_ids = serializers.CharField(required=False, allow_blank=True)
    eligibility = serializers.ChoiceField(required=False, choices=ELIGIBILITY_CHOICES)
    field = serializers.ChoiceField(required=False, choices=FIELD_CHOICES)
    region = serializers.ChoiceField(required=False, choices=REGION_CHOICES)
    dev_only = serializers.BooleanField(required=False, default=True)
    open_only = serializers.BooleanField(required=False, default=False)
    sort = serializers.ChoiceField(required=False, choices=SORT_CHOICES, default="latest")
    page = serializers.IntegerField(required=False, min_value=1, default=1)
    size = serializers.IntegerField(required=False, min_value=1, max_value=MAX_PAGE_SIZE, default=20)

    def validate(self, attrs):
        if attrs["page"] * attrs["size"] > MAX_RESULT_WINDOW:
            raise serializers.ValidationError({"page": ["조회할 수 있는 범위를 넘었습니다."]})
        return attrs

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
            "field_raw",
            "field",
            "region_raw",
            "region",
            "activity_period",
            "prize",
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
