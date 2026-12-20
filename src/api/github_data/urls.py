from django.urls import path

from github_data import views

urlpatterns = [
    path("me/github", views.MyGithubView.as_view()),
    path("me/github/oauth/start", views.MyGithubOAuthStartView.as_view()),
    path("me/github/oauth/callback", views.MyGithubOAuthCallbackView.as_view()),
    path("me/github/authorization", views.MyGithubAuthorizationView.as_view()),
]
