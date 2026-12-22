from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from common.responses import success
from notifications import services


class PostContactView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, post_id):
        log = services.contact_author(request.user, post_id)
        return _result(log)


class StudentContactView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, user_id):
        log = services.contact_student(request.user, user_id)
        return _result(log)


def _result(log):
    return success({"notification_status": log.status, "receipt_status": log.receipt_status}, status=201)
