from django.urls import path

from recruitment import views

urlpatterns = [
    path("choices", views.ChoiceListView.as_view()),
    path("recruitment-posts", views.PostListView.as_view()),
    path("recruitment-posts/<uuid:post_id>", views.PostDetailView.as_view()),
    path("me/recruitment-posts", views.MyPostListView.as_view()),
]
