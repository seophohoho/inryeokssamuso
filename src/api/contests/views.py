from rest_framework.views import APIView

from activity import services as activity_services
from activity.client_mode import client_mode
from activity.models import ActivityEvent
from common.exceptions import ApiError
from common.responses import success
from contests import selectors
from contests.serializers import ContestDetailSerializer, ContestQuerySerializer


class ContestListView(APIView):
    def get(self, request):
        query = ContestQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        params = query.validated_data
        contests, total = selectors.search_contests(
            keyword=params.get("keyword"),
            kind=params.get("kind"),
            technology_ids=params.get("technology_ids"),
            eligibility=params.get("eligibility"),
            field=params.get("field"),
            region=params.get("region"),
            dev_only=params["dev_only"],
            open_only=params["open_only"],
            sort=params["sort"],
            page=params["page"],
            size=params["size"],
        )
        activity_services.record_search(
            request.user.pk, ActivityEvent.Kind.CONTEST_SEARCH, client_mode(request), params.get("keyword"), total
        )
        return success(
            {"items": contests},
            meta={"page": params["page"], "size": params["size"], "total": total},
        )


class ContestDetailView(APIView):
    def get(self, request, contest_id):
        contest = selectors.get_contest(contest_id)
        if contest is None:
            raise ApiError("NOT_FOUND", "공모전이 없습니다.", 404)
        activity_services.record_view(
            request.user.pk, ActivityEvent.Kind.CONTEST_VIEW, client_mode(request), contest_id
        )
        return success(ContestDetailSerializer(contest).data)
