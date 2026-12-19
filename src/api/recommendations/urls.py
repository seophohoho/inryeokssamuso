from django.urls import path

from recommendations import views

urlpatterns = [
    path("recommendations", views.RecommendationListView.as_view()),
    path("recommendations/<uuid:recommendation_id>", views.RecommendationDetailView.as_view()),
]
