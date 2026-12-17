from django.urls import path

from notifications import views

urlpatterns = [
    path("recruitment-posts/<uuid:post_id>/contacts", views.PostContactView.as_view()),
    path("students/<uuid:user_id>/contacts", views.StudentContactView.as_view()),
]
