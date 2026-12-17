from django.urls import path

from profiles import views

urlpatterns = [
    path("me/profile", views.MyProfileView.as_view()),
    path("me/profile/projects", views.MyProjectsView.as_view()),
    path("me/profile/projects/<uuid:project_id>", views.MyProjectView.as_view()),
    path("me/onboarding", views.MyOnboardingView.as_view()),
]
