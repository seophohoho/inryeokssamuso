from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from common.exceptions import ApiError
from common.responses import success
from matching import selectors, services
from matching.serializers import (
    JoinProposalCreateSerializer,
    JoinRequestCreateSerializer,
    MatchQuerySerializer,
    MatchStatusSerializer,
    join_proposal_data,
    join_request_data,
)


class MatchingView(APIView):
    permission_classes = [IsAuthenticated]

    def read(self, serializer_class, data):
        serializer = serializer_class(data=data)
        serializer.is_valid(raise_exception=True)
        return serializer.validated_data

    def check_author(self, post_id):
        post = selectors.get_post(post_id)
        if post is None:
            raise ApiError("NOT_FOUND", "모집글이 없습니다.", 404)
        if post.author_id != self.request.user.pk:
            raise ApiError("FORBIDDEN", "작성자만 볼 수 있습니다.", 403)

    def page(self, list_matches, to_data, **owner):
        query = self.read(MatchQuerySerializer, self.request.query_params)
        matches, total = list_matches(**query, **owner)
        return success(
            {"items": [to_data(match) for match in matches]},
            meta={"page": query["page"], "size": query["size"], "total": total},
        )


def _join_request_result(result, status=200):
    join_request, notification_status = result
    return success(
        {"join_request": join_request_data(join_request), "notification_status": notification_status}, status=status
    )


def _join_proposal_result(result, status=200):
    join_proposal, notification_status = result
    return success(
        {"join_proposal": join_proposal_data(join_proposal), "notification_status": notification_status},
        status=status,
    )


class PostJoinRequestsView(MatchingView):
    def get(self, request, post_id):
        self.check_author(post_id)
        return self.page(selectors.list_join_requests, join_request_data, post_id=post_id)

    def post(self, request, post_id):
        data = self.read(JoinRequestCreateSerializer, request.data)
        return _join_request_result(services.create_join_request(request.user, post_id, **data), status=201)


class MyJoinRequestsView(MatchingView):
    def get(self, request):
        return self.page(selectors.list_join_requests, join_request_data, applicant_id=request.user.pk)


class JoinRequestView(MatchingView):
    def patch(self, request, request_id):
        data = self.read(MatchStatusSerializer, request.data)
        return _join_request_result(services.change_join_request(request.user, request_id, data["status"]))


class PostJoinProposalsView(MatchingView):
    def get(self, request, post_id):
        self.check_author(post_id)
        return self.page(selectors.list_join_proposals, join_proposal_data, post_id=post_id)

    def post(self, request, post_id):
        data = self.read(JoinProposalCreateSerializer, request.data)
        return _join_proposal_result(services.create_join_proposal(request.user, post_id, **data), status=201)


class MyJoinProposalsView(MatchingView):
    def get(self, request):
        return self.page(selectors.list_join_proposals, join_proposal_data, invitee_id=request.user.pk)


class JoinProposalView(MatchingView):
    def patch(self, request, proposal_id):
        data = self.read(MatchStatusSerializer, request.data)
        return _join_proposal_result(services.change_join_proposal(request.user, proposal_id, data["status"]))
