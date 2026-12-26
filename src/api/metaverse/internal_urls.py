from django.urls import path

from metaverse import views

urlpatterns = [
    path("positions", views.InternalPositionsView.as_view()),
    path("characters/<uuid:user_id>", views.InternalCharacterView.as_view()),
    path("chat-messages", views.InternalChatMessagesView.as_view()),
    path("study-sessions", views.InternalStudySessionsView.as_view()),
    path("study-sessions/<uuid:session_id>", views.InternalStudySessionView.as_view()),
    path("popularity-votes", views.InternalPopularityVotesView.as_view()),
]
