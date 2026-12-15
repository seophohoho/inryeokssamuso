from django.urls import path

from technologies import views

urlpatterns = [
    path("technologies", views.TechnologyListView.as_view()),
]
