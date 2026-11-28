"""Root URL configuration for Editorial Workflow."""

from django.contrib import admin
from django.urls import include, path

from accounts.views import home_view

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", home_view, name="home"),
    path("", include("accounts.urls")),
    path("", include("editorial.urls")),
]
