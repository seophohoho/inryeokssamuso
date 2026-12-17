from django.utils import timezone
from rest_framework import serializers

from matching.models import MatchStatus

MAX_MESSAGE_LENGTH = 500
MAX_PAGE_SIZE = 100
WITHDRAWN_NICKNAME = "탈퇴한 사용자"


class MatchQuerySerializer(serializers.Serializer):
    status = serializers.ChoiceField(required=False, choices=MatchStatus.choices)
    page = serializers.IntegerField(required=False, min_value=1, default=1)
    size = serializers.IntegerField(required=False, min_value=1, max_value=MAX_PAGE_SIZE, default=20)


class JoinRequestCreateSerializer(serializers.Serializer):
    message = serializers.CharField(
        required=False, allow_null=True, allow_blank=True, default=None, max_length=MAX_MESSAGE_LENGTH
    )

    def validate_message(self, value):
        return value or None


class JoinProposalCreateSerializer(JoinRequestCreateSerializer):
    invitee_id = serializers.UUIDField()


class MatchStatusSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=[MatchStatus.ACCEPTED, MatchStatus.REJECTED, MatchStatus.CANCELED])


def join_request_data(join_request):
    return {**_match_data(join_request), "applicant": _contact(join_request.applicant)}


def join_proposal_data(join_proposal):
    return {**_match_data(join_proposal), "invitee": _contact(join_proposal.invitee)}


def _match_data(match):
    return {
        "id": str(match.pk),
        "status": match.status,
        "message": match.message,
        "post": {
            "id": str(match.post.pk),
            "title": match.post.title,
            "status": match.post.status,
            "is_deleted": match.post.deleted_at is not None,
        },
        "created_at": _time(match.created_at),
        "responded_at": _time(match.responded_at),
    }


def _contact(user):
    withdrawn = user.deleted_at is not None
    return {
        "user_id": str(user.pk),
        "nickname": WITHDRAWN_NICKNAME if withdrawn else user.nickname,
        "mattermost_username": None if withdrawn else user.mattermost_username,
    }


def _time(value):
    return timezone.localtime(value).isoformat() if value is not None else None
