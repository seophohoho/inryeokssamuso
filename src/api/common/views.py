from rest_framework.permissions import AllowAny
from rest_framework.views import APIView

from common.responses import failure, success
from common.selectors import database_is_available


class HealthView(APIView):
    authentication_classes: list = []
    permission_classes = [AllowAny]

    def get(self, request):
        if not database_is_available():
            return failure("DATABASE_UNAVAILABLE", "DB에 연결할 수 없습니다.", 503)
        return success({"status": "ok", "database": "ok"})
