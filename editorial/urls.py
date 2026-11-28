"""URL routes for editorial sections and assignments."""

from django.urls import path

from . import views

app_name = "editorial"

urlpatterns = [
    path("sections/", views.section_list_view, name="section_list"),
    path("sections/new/", views.section_create_view, name="section_create"),
    path("sections/<int:pk>/", views.section_detail_view, name="section_detail"),
    path("sections/<int:pk>/edit/", views.section_edit_view, name="section_edit"),
    path("sections/<int:pk>/archive/", views.section_archive_view, name="section_archive"),
    path("sections/<int:pk>/restore/", views.section_restore_view, name="section_restore"),
    path("sections/<int:pk>/writers/assign/", views.assign_writer_view, name="assign_writer"),
    path(
        "sections/<int:pk>/writers/<int:writer_id>/remove/",
        views.remove_writer_view,
        name="remove_writer",
    ),
]
