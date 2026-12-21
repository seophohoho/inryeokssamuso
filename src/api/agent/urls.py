from django.urls import path

from agent import views

urlpatterns = [
    path("agent/conversations", views.ConversationListView.as_view()),
    path("agent/conversations/<uuid:conversation_id>", views.ConversationDetailView.as_view()),
    path("agent/conversations/<uuid:conversation_id>/messages", views.MessageListView.as_view()),
]
