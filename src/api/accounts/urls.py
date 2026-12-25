from django.urls import path

from accounts import views

urlpatterns = [
    path("auth/csrf-token", views.CsrfTokenView.as_view()),
    path("auth/signup-codes", views.SignupCodeView.as_view()),
    path("auth/verification-status", views.VerificationStatusView.as_view()),
    path("auth/mattermost/slash", views.MattermostSlashCommandView.as_view()),
    path("auth/accounts", views.AccountView.as_view()),
    path("auth/sessions", views.SessionView.as_view()),
    path("auth/sessions/current", views.CurrentSessionView.as_view()),
    path("auth/tokens", views.TokenView.as_view()),
    path("auth/password-reset-codes", views.PasswordResetCodeView.as_view()),
    path("auth/password-resets", views.PasswordResetView.as_view()),
    path("me", views.MeView.as_view()),
    path("me/nickname", views.MyNicknameView.as_view()),
    path("me/nickname-availability", views.NicknameAvailabilityView.as_view()),
]
