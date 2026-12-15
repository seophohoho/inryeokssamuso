from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from common.responses import success
from technologies import selectors


class TechnologyListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return success(selectors.list_technologies())
