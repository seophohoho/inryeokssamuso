from django.urls import path

from metaverse import views

urlpatterns = [
    path("me/character", views.MyCharacterView.as_view()),
    path("me/onboarding/completion", views.MyOnboardingCompletionView.as_view()),
    path("me/items", views.MyItemsView.as_view()),
    path("me/drink-orders", views.MyDrinkOrdersView.as_view()),
    path("me/study-sessions", views.MyStudySessionsView.as_view()),
    path("me/study-sessions/<uuid:session_id>", views.MyStudySessionView.as_view()),
    path("realtime/tickets", views.RealtimeTicketView.as_view()),
    path("chat-messages", views.ChatMessagesView.as_view()),
]
