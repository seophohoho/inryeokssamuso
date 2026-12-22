from django.utils import timezone
from rest_framework.views import APIView

from activity import services as activity_services
from activity.client_mode import client_mode
from activity.models import ActivityEvent
from common.exceptions import ApiError
from common.responses import success
from recruitment import selectors, services
from recruitment.serializers import (
    MyPostQuerySerializer,
    PostInputSerializer,
    PostQuerySerializer,
    PostStatusSerializer,
)


def _validated(serializer_class, data):
    serializer = serializer_class(data=data)
    serializer.is_valid(raise_exception=True)
    return serializer.validated_data


def _detail(post_id):
    detail = selectors.get_post_detail(post_id)
    if detail is None:
        raise ApiError("NOT_FOUND", "모집글이 없습니다.", 404)
    return detail


def _page(items, total, params):
    return success({"items": items}, meta={"page": params["page"], "size": params["size"], "total": total})


class ChoiceListView(APIView):
    def get(self, request):
        return success(selectors.list_choices())


class PostListView(APIView):
    def get(self, request):
        params = _validated(PostQuerySerializer, request.query_params)
        items, total = selectors.search_posts(**params)
        activity_services.record_search(
            request.user.pk, ActivityEvent.Kind.POST_SEARCH, client_mode(request), params.get("keyword"), total
        )
        return _page(items, total, params)

    def post(self, request):
        post = services.create_post(request.user.pk, _validated(PostInputSerializer, request.data))
        return success(_detail(post.pk), status=201)


class PostDetailView(APIView):
    def get(self, request, post_id):
        detail = _detail(post_id)
        activity_services.record_view(
            request.user.pk, ActivityEvent.Kind.POST_VIEW, client_mode(request), post_id
        )
        return success(detail)

    def put(self, request, post_id):
        services.update_post(request.user.pk, post_id, _validated(PostInputSerializer, request.data))
        return success(_detail(post_id))

    def patch(self, request, post_id):
        status = _validated(PostStatusSerializer, request.data)["status"]
        post = services.change_status(request.user.pk, post_id, status)
        closed_at = timezone.localtime(post.closed_at).isoformat() if post.closed_at else None
        return success({"id": str(post.pk), "status": post.status, "closed_at": closed_at})

    def delete(self, request, post_id):
        services.delete_post(request.user.pk, post_id)
        return success(None)


class MyPostListView(APIView):
    def get(self, request):
        params = _validated(MyPostQuerySerializer, request.query_params)
        items, total = selectors.list_my_posts(request.user.pk, **params)
        return _page(items, total, params)
