from django.urls import path

from profiles import student_views, views

urlpatterns = [
    path("me/profile", views.MyProfileView.as_view()),
    path("me/profile/projects", views.MyProjectsView.as_view()),
    path("me/profile/projects/<uuid:project_id>", views.MyProjectView.as_view()),
    path("me/onboarding", views.MyOnboardingView.as_view()),
    path("profile-photos/<uuid:photo_key>", views.ProfilePhotoView.as_view()),
    path("students", student_views.StudentListView.as_view()),
    path("students/<uuid:user_id>", student_views.StudentDetailView.as_view()),
]
