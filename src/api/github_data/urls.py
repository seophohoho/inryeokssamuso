from django.urls import path

from github_data import views

urlpatterns = [path("me/github", views.MyGithubView.as_view())]
