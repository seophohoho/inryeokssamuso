from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from activity import services as activity_services
from activity.client_mode import client_mode
from activity.models import ActivityEvent
from common.exceptions import ApiError
from common.responses import success
from profiles import student_selectors
from profiles.student_serializers import StudentQuerySerializer


class StudentListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        serializer = StudentQuerySerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        params = serializer.validated_data
        students, total = student_selectors.search_students(viewer_id=request.user.pk, **params)
        activity_services.record_search(
            request.user.pk, ActivityEvent.Kind.STUDENT_SEARCH, client_mode(request), params.get("keyword"), total
        )
        return success(
            {"items": students},
            meta={"page": params["page"], "size": params["size"], "total": total},
        )


class StudentDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, user_id):
        student = student_selectors.get_student_detail(user_id)
        if student is None:
            raise ApiError("NOT_FOUND", "교육생이 없습니다.", 404)
        activity_services.record_view(
            request.user.pk, ActivityEvent.Kind.STUDENT_VIEW, client_mode(request), user_id
        )
        return success(student)
