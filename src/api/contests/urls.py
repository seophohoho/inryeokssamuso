from django.urls import path

from contests.views import ContestDetailView, ContestListView

urlpatterns = [
    path("contests", ContestListView.as_view()),
    path("contests/<uuid:contest_id>", ContestDetailView.as_view()),
]
