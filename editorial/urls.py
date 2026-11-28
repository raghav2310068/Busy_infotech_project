"""URL routes for editorial sections, assignments, articles, and revisions."""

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
    path("articles/", views.article_list_view, name="article_list"),
    path("articles/calendar.csv", views.editorial_calendar_csv_view, name="calendar_csv"),
    path("alerts/overdue/", views.overdue_alerts_view, name="overdue_alerts"),
    path("alerts/overdue/<int:pk>/dismiss/", views.overdue_alert_dismiss_view, name="overdue_alert_dismiss"),
    path("articles/mine/", views.my_articles_view, name="my_articles"),
    path("articles/new/", views.article_create_view, name="article_create"),
    path("articles/<int:pk>/", views.article_detail_view, name="article_detail"),
    path("articles/<int:pk>/writers/assign/", views.article_assign_writer_view, name="article_assign_writer"),
    path(
        "articles/<int:pk>/writers/<int:writer_id>/remove/",
        views.article_remove_writer_view,
        name="article_remove_writer",
    ),
    path("articles/<int:pk>/edit/", views.article_edit_view, name="article_edit"),
    path("articles/<int:pk>/submit/", views.article_submit_view, name="article_submit"),
    path("articles/<int:pk>/approve/", views.article_approve_view, name="article_approve"),
    path("articles/<int:pk>/schedule/", views.article_schedule_view, name="article_schedule"),
    path("articles/<int:pk>/publish/", views.article_publish_view, name="article_publish"),
    path("articles/<int:pk>/unpublish/", views.article_unpublish_view, name="article_unpublish"),
    path("articles/<int:pk>/comments/", views.article_comment_view, name="article_comment"),
    path("articles/<int:pk>/revisions/new/", views.revision_open_view, name="revision_open"),
    path(
        "articles/<int:pk>/revisions/<int:rev_pk>/edit/",
        views.revision_edit_view,
        name="revision_edit",
    ),
    path(
        "articles/<int:pk>/revisions/<int:rev_pk>/submit/",
        views.revision_submit_view,
        name="revision_submit",
    ),
    path(
        "articles/<int:pk>/revisions/<int:rev_pk>/approve/",
        views.revision_approve_view,
        name="revision_approve",
    ),
    path(
        "articles/<int:pk>/revisions/<int:rev_pk>/schedule/",
        views.revision_schedule_view,
        name="revision_schedule",
    ),
    path(
        "articles/<int:pk>/revisions/<int:rev_pk>/publish/",
        views.revision_publish_view,
        name="revision_publish",
    ),
    path(
        "articles/<int:pk>/revisions/<int:rev_pk>/unpublish/",
        views.revision_unpublish_view,
        name="revision_unpublish",
    ),
]
