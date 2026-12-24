from django.urls import path

from metaverse import views

urlpatterns = [
    path("me/character", views.MyCharacterView.as_view()),
    path("me/pending-guides/<str:guide_key>", views.MyPendingGuideView.as_view()),
    path("me/onboarding/completion", views.MyOnboardingCompletionView.as_view()),
    path("me/items", views.MyItemsView.as_view()),
    path("me/drink-orders", views.MyDrinkOrdersView.as_view()),
    path("me/drink-effects", views.MyDrinkEffectsView.as_view()),
    path("me/gacha", views.MyGachaView.as_view()),
    path("me/gacha/pulls", views.MyGachaPullsView.as_view()),
    path("realtime/tickets", views.RealtimeTicketView.as_view()),
    path("chat-messages", views.ChatMessagesView.as_view()),
]
