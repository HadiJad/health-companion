"""مسیرهای احراز هویت."""

from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("signup/", views.SignUpView.as_view(), name="signup"),
    path("login/", views.SignInView.as_view(), name="login"),
    path("logout/", views.SignOutView.as_view(), name="logout"),
    path("password-change/", views.PasswordChangeScreenView.as_view(), name="password_change"),
    path("password-change/done/", views.PasswordChangeDoneScreenView.as_view(), name="password_change_done"),
    path("profile/", views.ProfileEditView.as_view(), name="profile"),
]
