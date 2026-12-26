from django.utils import timezone
from rest_framework import serializers

from accounts.models import NICKNAME_MAX_LENGTH
from metaverse import catalog
from metaverse.models import PET_KEY_MAX_LENGTH, PET_NICKNAME_MAX_LENGTH, Direction, GachaPull
from profiles.serializers import OnboardingSerializer
from recruitment.selectors import WITHDRAWN_NICKNAME

HEX_COLOR = r"^#[0-9a-f]{6}$"


class OutfitSerializer(serializers.Serializer):
    hair = serializers.CharField(max_length=50, allow_null=True)
    hair_color = serializers.RegexField(HEX_COLOR, allow_null=True)
    hat = serializers.CharField(max_length=50, allow_null=True)
    glasses = serializers.CharField(max_length=50, allow_null=True)
    top = serializers.CharField(max_length=50)
    bottom = serializers.CharField(max_length=50)
    shoes = serializers.CharField(max_length=50, allow_null=True)
    laptop = serializers.CharField(max_length=50, required=False)
    vehicle = serializers.CharField(max_length=50, allow_null=True, required=False)
    vehicle_color = serializers.RegexField(HEX_COLOR, allow_null=True, required=False)
    riding = serializers.BooleanField(required=False)


class CharacterSerializer(serializers.Serializer):
    avatar_key = serializers.CharField(max_length=50)
    skin_color = serializers.RegexField(HEX_COLOR)
    outfit = OutfitSerializer()
    nickname = serializers.CharField(max_length=NICKNAME_MAX_LENGTH, required=False)


class OnboardingCompletionSerializer(serializers.Serializer):
    answers = OnboardingSerializer()
    character = CharacterSerializer()


class ItemPurchaseSerializer(serializers.Serializer):
    item_key = serializers.CharField(max_length=80)


class PetRenameSerializer(serializers.Serializer):
    nickname = serializers.CharField(max_length=PET_NICKNAME_MAX_LENGTH, allow_null=True)


class ActivePetSerializer(serializers.Serializer):
    pet_key = serializers.CharField(max_length=PET_KEY_MAX_LENGTH, allow_null=True)


class DrinkOrderSerializer(serializers.Serializer):
    drink_key = serializers.CharField(max_length=50)
    replaces_until = serializers.DateTimeField(required=False, allow_null=True)


class GachaPullSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    draw_count = serializers.ChoiceField(choices=[1, 10])
    paid_with = serializers.ChoiceField(choices=GachaPull.PaidWith.values)


class StudyEndSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=["ENDED"])


class PositionSerializer(serializers.Serializer):
    user_id = serializers.UUIDField()
    map_key = serializers.CharField(max_length=50)
    x = serializers.FloatField()
    y = serializers.FloatField()
    direction = serializers.ChoiceField(choices=Direction.choices)
    updated_at = serializers.DateTimeField()


class PositionsSaveSerializer(serializers.Serializer):
    positions = PositionSerializer(many=True)


class ChatMessageCreateSerializer(serializers.Serializer):
    sender_id = serializers.UUIDField()
    channel_no = serializers.IntegerField(min_value=1, max_value=32767)
    content = serializers.CharField(max_length=500)
    sent_at = serializers.DateTimeField()


class ChatMessageQuerySerializer(serializers.Serializer):
    channel_no = serializers.IntegerField(min_value=1, max_value=32767)
    size = serializers.IntegerField(min_value=1, max_value=100, default=50)
    before = serializers.DateTimeField(required=False)


class StudyStartSerializer(serializers.Serializer):
    user_id = serializers.UUIDField()


class PopularityVoteSerializer(serializers.Serializer):
    voter_id = serializers.UUIDField()
    target_id = serializers.UUIDField()
    value = serializers.ChoiceField(choices=[1, -1])


def chat_message_data(message):
    nickname = message.sender.shown_nickname if message.sender.deleted_at is None else WITHDRAWN_NICKNAME
    return {
        "id": str(message.pk),
        "sender": {"user_id": str(message.sender_id), "nickname": nickname},
        "channel_no": message.channel_no,
        "content": message.content,
        "sent_at": timezone.localtime(message.sent_at).isoformat(),
    }


def gacha_pull_data(result):
    return {
        "id": str(result["pull"].pk),
        "draws": [
            {"item_key": draw.item_key, "grade": draw.grade, "is_duplicate": draw.is_duplicate}
            for draw in result["draws"]
        ],
        "points": result["points"],
        "tickets": result["tickets"],
        "duplicate_percent": result["duplicate_percent"],
    }


def character_data(character):
    return {
        "avatar_key": character.avatar_key,
        "skin_color": character.skin_color,
        "outfit": catalog.full_outfit(character.outfit),
        "pending_guides": character.pending_guides,
        "updated_at": timezone.localtime(character.updated_at).isoformat(),
    }
