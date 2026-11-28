"""URL routes for authentication and accounts."""

from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("login/", views.NewsroomLoginView.as_view(), name="login"),
    path("logout/", views.NewsroomLogoutView.as_view(), name="logout"),
    path("signup/", views.signup_view, name="signup"),
    path("team/", views.team_list_view, name="team"),
    path("team/<int:user_id>/request-editor/", views.request_editor_promotion_view, name="request_editor_promotion"),
    path("team/promotions/<int:promotion_id>/approve/", views.approve_editor_promotion_view, name="approve_editor_promotion"),
    path("notifications/", views.notification_list_view, name="notifications"),
    path("notifications/<int:notification_id>/read/", views.notification_read_view, name="notification_read"),
]
