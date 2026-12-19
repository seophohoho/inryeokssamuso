from django.utils import timezone
from rest_framework import serializers

from accounts.models import NICKNAME_MAX_LENGTH
from metaverse import catalog
from profiles.serializers import OnboardingSerializer

HEX_COLOR = r"^#[0-9a-f]{6}$"


class OutfitSerializer(serializers.Serializer):
    hair = serializers.CharField(max_length=50, allow_null=True)
    hair_color = serializers.RegexField(HEX_COLOR, allow_null=True)
    hat = serializers.CharField(max_length=50, allow_null=True)
    glasses = serializers.CharField(max_length=50, allow_null=True)
    top = serializers.CharField(max_length=50)
    bottom = serializers.CharField(max_length=50)
    shoes = serializers.CharField(max_length=50, allow_null=True)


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


class DrinkOrderSerializer(serializers.Serializer):
    drink_key = serializers.CharField(max_length=50)


class StudyEndSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=["ENDED"])


def character_data(character):
    return {
        "avatar_key": character.avatar_key,
        "skin_color": character.skin_color,
        "outfit": {name: character.outfit.get(name) for name in (*catalog.SLOTS, "hair_color")},
        "updated_at": timezone.localtime(character.updated_at).isoformat(),
    }
