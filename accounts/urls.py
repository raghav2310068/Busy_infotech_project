"""URL routes for authentication and accounts."""

from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("login/", views.NewsroomLoginView.as_view(), name="login"),
    path("logout/", views.NewsroomLogoutView.as_view(), name="logout"),
    path("signup/", views.signup_view, name="signup"),
    path("team/", views.team_list_view, name="team"),
]
