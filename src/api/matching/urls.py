from django.urls import path

from matching import views

urlpatterns = [
    path("recruitment-posts/<uuid:post_id>/join-requests", views.PostJoinRequestsView.as_view()),
    path("me/join-requests", views.MyJoinRequestsView.as_view()),
    path("join-requests/<uuid:request_id>", views.JoinRequestView.as_view()),
    path("recruitment-posts/<uuid:post_id>/join-proposals", views.PostJoinProposalsView.as_view()),
    path("me/join-proposals", views.MyJoinProposalsView.as_view()),
    path("join-proposals/<uuid:proposal_id>", views.JoinProposalView.as_view()),
]
