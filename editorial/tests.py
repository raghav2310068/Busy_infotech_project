"""Tests for Goals 2, 3, 4, 5, and 9: sections, assignments, articles, lifecycle, revisions, timeline."""

from datetime import timedelta

from django.core.exceptions import PermissionDenied, ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from editorial.models import (
    Article,
    ArticleComment,
    ArticleEvent,
    ArticleStatus,
    ArticleWriterAssignment,
    Section,
    SectionAssignment,
)
from editorial.services import (
    add_article_comment,
    assign_writer_to_article,
    approve_article,
    approve_revision,
    archive_section,
    assign_writer_to_section,
    create_article,
    create_section,
    edit_article,
    open_revision,
    publish_article,
    publish_revision,
    remove_writer_from_section,
    remove_writer_from_article,
    restore_section,
    schedule_article,
    submit_article,
    submit_revision,
    unpublish_article,
    visible_sections_for,
)


class SectionsAndAssignmentsTests(TestCase):
    def setUp(self) -> None:
        self.editor1 = User.objects.create_user(
            email="maya@newsroom.test",
            password="pw",
            full_name="Maya Lin",
            role=User.Role.EDITOR,
        )
        self.editor2 = User.objects.create_user(
            email="omar@newsroom.test",
            password="pw",
            full_name="Omar Patel",
            role=User.Role.EDITOR,
        )
        self.writer1 = User.objects.create_user(
            email="elena@newsroom.test",
            password="pw",
            full_name="Elena Rostova",
            role=User.Role.WRITER,
        )
        self.writer2 = User.objects.create_user(
            email="devon@newsroom.test",
            password="pw",
            full_name="Devon Brooks",
            role=User.Role.WRITER,
        )
        self.politics = create_section(
            actor=self.editor1,
            name="Politics",
            description="Policy and elections",
            owning_editor=self.editor1,
        )
        self.tech = create_section(
            actor=self.editor2,
            name="Tech",
            description="Software and AI",
            owning_editor=self.editor2,
        )
        assign_writer_to_section(actor=self.editor1, section=self.politics, writer=self.writer1)

    def test_writer_cannot_create_edit_archive_restore_or_assign_section(self) -> None:
        self.client.force_login(self.writer1)

        self.assertEqual(
            self.client.post(
                reverse("editorial:section_create"),
                {"name": "Science", "description": "Lab news", "owning_editor": self.editor1.pk},
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.post(
                reverse("editorial:section_edit", args=[self.politics.pk]),
                {"name": "Renamed", "description": "x", "owning_editor": self.editor1.pk},
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.post(reverse("editorial:section_archive", args=[self.politics.pk])).status_code,
            403,
        )
        self.assertEqual(
            self.client.post(reverse("editorial:section_restore", args=[self.politics.pk])).status_code,
            403,
        )
        self.assertEqual(
            self.client.post(
                reverse("editorial:assign_writer", args=[self.politics.pk]),
                {"writer": self.writer2.pk},
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.post(
                reverse("editorial:remove_writer", args=[self.politics.pk, self.writer1.pk])
            ).status_code,
            403,
        )

    def test_writer_only_sees_assigned_non_archived_sections(self) -> None:
        self.client.force_login(self.writer1)
        list_resp = self.client.get(reverse("editorial:section_list"))
        self.assertEqual(list_resp.status_code, 200)
        self.assertContains(list_resp, "Politics")
        self.assertNotContains(list_resp, "Tech")

        # Unassigned section detail returns 403
        unassigned_resp = self.client.get(reverse("editorial:section_detail", args=[self.tech.pk]))
        self.assertEqual(unassigned_resp.status_code, 403)

        # Assigned section detail returns 200
        assigned_resp = self.client.get(reverse("editorial:section_detail", args=[self.politics.pk]))
        self.assertEqual(assigned_resp.status_code, 200)

    def test_archive_and_restore_preserves_data_and_hides_from_defaults(self) -> None:
        archive_section(actor=self.editor1, section=self.politics)
        self.politics.refresh_from_db()
        self.assertTrue(self.politics.is_archived)
        self.assertTrue(SectionAssignment.objects.filter(section=self.politics, writer=self.writer1).exists())

        # Hidden from default visible_sections_for(editor) and all writer views
        self.assertNotIn(self.politics, list(visible_sections_for(self.editor1, include_archived=False)))
        self.assertIn(self.politics, list(visible_sections_for(self.editor1, include_archived=True)))
        self.assertNotIn(self.politics, list(visible_sections_for(self.writer1)))

        # Writer gets 403 on archived section even if previously assigned
        self.client.force_login(self.writer1)
        self.assertEqual(
            self.client.get(reverse("editorial:section_detail", args=[self.politics.pk])).status_code,
            403,
        )

        # Restore brings section and its assignments back
        restore_section(actor=self.editor1, section=self.politics)
        self.assertIn(self.politics, list(visible_sections_for(self.writer1)))

    def test_only_writers_can_be_assigned_and_no_duplicates(self) -> None:
        with self.assertRaises(ValidationError):
            assign_writer_to_section(actor=self.editor1, section=self.politics, writer=self.editor2)
        with self.assertRaises(ValidationError):
            assign_writer_to_section(actor=self.editor1, section=self.politics, writer=self.writer1)
        with self.assertRaises(PermissionDenied):
            assign_writer_to_section(actor=self.writer1, section=self.tech, writer=self.writer2)

        remove_writer_from_section(actor=self.editor1, section=self.politics, writer=self.writer1)
        self.assertFalse(SectionAssignment.objects.filter(section=self.politics, writer=self.writer1).exists())


class ArticlesLifecycleRevisionsTimelineTests(TestCase):
    def setUp(self) -> None:
        self.editor1 = User.objects.create_user(
            email="maya@newsroom.test",
            password="pw",
            full_name="Maya Lin",
            role=User.Role.EDITOR,
        )
        self.editor2 = User.objects.create_user(
            email="omar@newsroom.test",
            password="pw",
            full_name="Omar Patel",
            role=User.Role.EDITOR,
        )
        self.writer1 = User.objects.create_user(
            email="elena@newsroom.test",
            password="pw",
            full_name="Elena Rostova",
            role=User.Role.WRITER,
        )
        self.writer2 = User.objects.create_user(
            email="devon@newsroom.test",
            password="pw",
            full_name="Devon Brooks",
            role=User.Role.WRITER,
        )
        self.politics = create_section(
            actor=self.editor1,
            name="Politics",
            description="Policy",
            owning_editor=self.editor1,
        )
        self.tech = create_section(
            actor=self.editor2,
            name="Tech",
            description="AI",
            owning_editor=self.editor2,
        )
        assign_writer_to_section(actor=self.editor1, section=self.politics, writer=self.writer1)

    def test_article_creation_ownership_and_my_articles(self) -> None:
        # Unassigned writer cannot create in Tech
        with self.assertRaises(PermissionDenied):
            create_article(actor=self.writer1, section=self.tech, title="T", body="B")

        # Assigned writer creates in Politics
        art = create_article(actor=self.writer1, section=self.politics, title="Budget Bill", body="Details")
        self.assertEqual(art.status, ArticleStatus.DRAFT)

        # Unrelated writer cannot view or edit Politics article
        self.client.force_login(self.writer2)
        self.assertEqual(self.client.get(reverse("editorial:article_detail", args=[art.pk])).status_code, 403)
        self.assertEqual(self.client.get(reverse("editorial:article_edit", args=[art.pk])).status_code, 403)

        # Author sees article on My Articles and in section detail
        self.client.force_login(self.writer1)
        my_resp = self.client.get(reverse("editorial:my_articles"))
        self.assertContains(my_resp, "Budget Bill")
        sec_resp = self.client.get(reverse("editorial:section_detail", args=[self.politics.pk]))
        self.assertContains(sec_resp, "Budget Bill")

    def test_non_self_approval_and_illegal_transitions_rejected(self) -> None:
        # Editor drafts an article and submits it
        editor_art = create_article(actor=self.editor1, section=self.politics, title="Op-Ed", body="Text")
        submit_article(actor=self.editor1, article=editor_art)

        # Author editor cannot approve their own article (service + HTTP 403)
        with self.assertRaises(PermissionDenied):
            approve_article(actor=self.editor1, article=editor_art)
        self.client.force_login(self.editor1)
        self.assertEqual(
            self.client.post(reverse("editorial:article_approve", args=[editor_art.pk])).status_code,
            403,
        )

        # Another editor CAN approve it
        approve_article(actor=self.editor2, article=editor_art)
        self.assertEqual(editor_art.status, ArticleStatus.APPROVED)

        # Illegal moves rejected with explanatory message (HTTP 400 / ValidationError)
        draft = create_article(actor=self.writer1, section=self.politics, title="Draft Piece", body="Body")
        with self.assertRaises(ValidationError):
            approve_article(actor=self.editor1, article=draft)
        with self.assertRaises(ValidationError):
            publish_article(actor=self.editor1, article=draft)
        with self.assertRaises(ValidationError):
            schedule_article(actor=self.editor1, article=draft, scheduled_for=timezone.now() + timedelta(hours=3))

        self.client.force_login(self.editor1)
        bad_resp = self.client.post(reverse("editorial:article_publish", args=[draft.pk]))
        self.assertEqual(bad_resp.status_code, 400)
        self.assertContains(bad_resp, "Only Approved or Scheduled articles can be published", status_code=400)

        # Past schedule time rejected
        with self.assertRaises(ValidationError):
            schedule_article(
                actor=self.editor2,
                article=editor_art,
                scheduled_for=timezone.now() - timedelta(minutes=5),
            )

    def test_editing_approved_or_scheduled_reverts_to_in_review(self) -> None:
        art = create_article(actor=self.writer1, section=self.politics, title="Policy Update", body="V1")
        submit_article(actor=self.writer1, article=art)
        approve_article(actor=self.editor1, article=art)
        schedule_article(actor=self.editor1, article=art, scheduled_for=timezone.now() + timedelta(days=1))
        self.assertEqual(art.status, ArticleStatus.SCHEDULED)

        # Editing content sends it back to In Review and clears scheduled_for
        edit_article(actor=self.writer1, article=art, title="Policy Update", body="V2 edited")
        art.refresh_from_db()
        self.assertEqual(art.status, ArticleStatus.IN_REVIEW)
        self.assertIsNone(art.scheduled_for)

    def test_published_article_requires_revision_and_timeline_is_immutable(self) -> None:
        art = create_article(actor=self.writer1, section=self.politics, title="Live Story", body="Original body")
        submit_article(actor=self.writer1, article=art)
        approve_article(actor=self.editor1, article=art)
        publish_article(actor=self.editor1, article=art)
        self.assertEqual(art.status, ArticleStatus.PUBLISHED)
        self.assertIsNotNone(art.published_at)

        # Unpublish goes back to Approved, then re-publish immediately
        unpublish_article(actor=self.editor1, article=art)
        self.assertEqual(art.status, ArticleStatus.APPROVED)
        publish_article(actor=self.editor1, article=art)
        self.assertEqual(art.status, ArticleStatus.PUBLISHED)

        # Direct edit on Published article is rejected
        with self.assertRaises(ValidationError):
            edit_article(actor=self.writer1, article=art, title="Edited", body="Hacked")

        # Open revision -> Draft -> In Review -> Approved -> Published replaces live content only on publish
        rev = open_revision(actor=self.writer1, article=art, title="Live Story v2", body="Updated body")
        self.assertEqual(rev.status, ArticleStatus.DRAFT)
        art.refresh_from_db()
        self.assertEqual(art.title, "Live Story")

        submit_revision(actor=self.writer1, revision=rev)
        approve_revision(actor=self.editor1, revision=rev)
        self.client.force_login(self.writer1)
        revision_edit_response = self.client.post(
            reverse("editorial:revision_edit", args=[art.pk, rev.pk]),
            {"title": "Live Story v2.1", "body": "Updated body 2"},
        )
        self.assertRedirects(revision_edit_response, reverse("editorial:article_detail", args=[art.pk]))
        rev.refresh_from_db()
        self.assertEqual(rev.status, ArticleStatus.IN_REVIEW)
        self.assertEqual(rev.title, "Live Story v2.1")

        approve_revision(actor=self.editor2, revision=rev)
        publish_revision(actor=self.editor2, revision=rev)
        art.refresh_from_db()
        self.assertEqual(art.title, "Live Story v2.1")
        self.assertEqual(art.body, "Updated body 2")

        # Comments and events cannot be edited or deleted (even by editors)
        comment = add_article_comment(actor=self.editor1, article=art, body="Good correction.")
        event = art.events.first()

        comment.body = "Tampered"
        with self.assertRaises(PermissionDenied):
            comment.save()
        with self.assertRaises(PermissionDenied):
            comment.delete()
        with self.assertRaises(PermissionDenied):
            ArticleComment.objects.filter(pk=comment.pk).update(body="Tampered")
        with self.assertRaises(PermissionDenied):
            ArticleComment.objects.filter(pk=comment.pk).delete()

        event.note = "Tampered"
        with self.assertRaises(PermissionDenied):
            event.save()
        with self.assertRaises(PermissionDenied):
            event.delete()
        with self.assertRaises(PermissionDenied):
            ArticleEvent.objects.filter(pk=event.pk).update(note="Tampered")
        with self.assertRaises(PermissionDenied):
            ArticleEvent.objects.filter(pk=event.pk).delete()

        # Detail page displays timeline events and comment
        self.client.force_login(self.writer1)
        detail_resp = self.client.get(reverse("editorial:article_detail", args=[art.pk]))
        self.assertContains(detail_resp, "Good correction.")
        self.assertContains(detail_resp, "Revision Published")


class ArticleDiscoveryBulkCalendarAndAlertsTests(TestCase):
    def setUp(self) -> None:
        self.editor = User.objects.create_user(
            email="desk@newsroom.test", password="pw", full_name="Desk Editor", role=User.Role.EDITOR
        )
        self.writer = User.objects.create_user(
            email="reporter@newsroom.test", password="pw", full_name="Reporter One", role=User.Role.WRITER
        )
        self.other_writer = User.objects.create_user(
            email="other@newsroom.test", password="pw", full_name="Reporter Two", role=User.Role.WRITER
        )
        self.section = create_section(actor=self.editor, name="Desk", description="News", owning_editor=self.editor)
        assign_writer_to_section(actor=self.editor, section=self.section, writer=self.writer)
        assign_writer_to_section(actor=self.editor, section=self.section, writer=self.other_writer)

    def _article(self, title="Sample", body="A searchable report", author=None):
        return create_article(actor=author or self.writer, section=self.section, title=title, body=body)

    def _approved(self, title="Approved", author=None):
        article = self._article(title=title, author=author)
        submit_article(actor=article.author, article=article)
        approve_article(actor=self.editor, article=article)
        return article

    def test_editor_assigns_at_most_two_additional_writers_and_assignees_can_edit(self) -> None:
        extra_writers = [
            User.objects.create_user(
                email=f"extra{index}@newsroom.test",
                password="pw",
                full_name=f"Extra Writer {index}",
                role=User.Role.WRITER,
            )
            for index in (3, 4)
        ]
        for writer in extra_writers:
            assign_writer_to_section(actor=self.editor, section=self.section, writer=writer)

        article = self._article(title="Collaborative article")
        self.assertEqual(article.writer_assignments.count(), 0)
        assign_writer_to_article(actor=self.editor, article=article, writer=self.other_writer)
        assign_writer_to_article(actor=self.editor, article=article, writer=extra_writers[0])
        self.assertEqual(article.writer_assignments.count(), 2)
        self.assertEqual(
            list(article.writer_assignments.order_by("slot").values_list("slot", flat=True)), [1, 2]
        )
        with self.assertRaises(ValidationError):
            assign_writer_to_article(actor=self.editor, article=article, writer=extra_writers[1])

        # Direct article assignment remains in force if section membership is later removed.
        remove_writer_from_section(actor=self.editor, section=self.section, writer=self.other_writer)

        self.client.force_login(self.other_writer)
        edit_response = self.client.post(
            reverse("editorial:article_edit", args=[article.pk]),
            {"title": "Edited by co-writer", "body": "Updated together."},
        )
        self.assertRedirects(edit_response, reverse("editorial:article_detail", args=[article.pk]))
        self.assertEqual(
            ArticleEvent.objects.filter(
                article=article,
                event_type=ArticleEvent.EventType.CONTENT_EDITED,
            ).count(),
            1,
        )
        article.refresh_from_db()
        self.assertEqual(article.title, "Edited by co-writer")
        submit_response = self.client.post(reverse("editorial:article_submit", args=[article.pk]))
        self.assertEqual(submit_response.status_code, 302)
        article.refresh_from_db()
        self.assertEqual(article.title, "Edited by co-writer")
        self.assertEqual(article.status, ArticleStatus.IN_REVIEW)

        self.client.force_login(self.editor)
        full_response = self.client.get(reverse("editorial:article_detail", args=[article.pk]))
        self.assertEqual(full_response.context["writer_assignment_count"], 2)
        self.assertIsNone(full_response.context["assign_writer_form"])
        remove_writer_from_article(actor=self.editor, article=article, writer=self.other_writer)
        self.assertEqual(article.writer_assignments.count(), 1)
        self.client.force_login(self.other_writer)
        denied = self.client.post(
            reverse("editorial:article_assign_writer", args=[article.pk]),
            {"writer": extra_writers[1].pk},
        )
        self.assertEqual(denied.status_code, 403)
        self.client.force_login(self.editor)
        assigned = self.client.post(
            reverse("editorial:article_assign_writer", args=[article.pk]),
            {"writer": extra_writers[1].pk},
        )
        self.assertEqual(assigned.status_code, 302)
        self.assertEqual(article.writer_assignments.count(), 2)

    def test_article_search_filters_sort_and_pagination_are_server_side(self) -> None:
        for index in range(22):
            self._article(title=f"Report {index:02d}", body="needle" if index == 21 else "ordinary copy")
        self.client.force_login(self.writer)
        response = self.client.get(
            reverse("editorial:article_list"), {"q": "needle", "section": self.section.pk, "status": "draft", "author": self.writer.pk}
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["total_matches"], 1)
        self.assertContains(response, "Report 21")
        self.assertNotContains(response, "Report 20")

        response = self.client.get(reverse("editorial:article_list"), {"sort": "status", "page": "2"})
        self.assertEqual(response.context["total_matches"], 22)
        self.assertEqual(len(response.context["articles"]), 2)
        self.assertEqual(response.context["page_obj"].number, 2)
        self.assertEqual(self.client.get(reverse("editorial:article_list"), {"page": "invalid"}).context["page_obj"].number, 1)

        later = self._approved("Later publish")
        sooner = self._approved("Sooner publish")
        schedule_article(actor=self.editor, article=later, scheduled_for=timezone.now() + timedelta(days=3))
        schedule_article(actor=self.editor, article=sooner, scheduled_for=timezone.now() + timedelta(days=1))
        ordered = self.client.get(
            reverse("editorial:article_list"), {"status": "scheduled", "sort": "publish_time"}
        )
        self.assertEqual(list(ordered.context["articles"]), [sooner, later])

    def test_bulk_schedule_returns_individual_success_and_failure(self) -> None:
        approved = self._approved("Ready")
        review = self._article("Needs review")
        submit_article(actor=self.writer, article=review)
        self.client.force_login(self.editor)
        response = self.client.post(
            reverse("editorial:article_list"),
            {
                "bulk_action": "schedule",
                "article_ids": [approved.pk, review.pk],
                "scheduled_for": (timezone.now() + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M"),
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["bulk_results"]), 2)
        self.assertTrue(response.context["bulk_results"][0]["ok"])
        self.assertFalse(response.context["bulk_results"][1]["ok"])
        self.assertIn("Only Approved articles can be scheduled", response.context["bulk_results"][1]["message"])
        approved.refresh_from_db()
        self.assertEqual(approved.status, ArticleStatus.SCHEDULED)

        response = self.client.post(
            reverse("editorial:article_list"),
            {"bulk_action": "unpublish", "article_ids": [approved.pk, review.pk]},
        )
        self.assertTrue(response.context["bulk_results"][0]["ok"])
        self.assertFalse(response.context["bulk_results"][1]["ok"])
        approved.refresh_from_db()
        self.assertEqual(approved.status, ArticleStatus.APPROVED)

    def test_writers_cannot_bulk_act_and_calendar_csv_has_scheduled_and_published(self) -> None:
        scheduled = self._approved("Scheduled item")
        schedule_article(actor=self.editor, article=scheduled, scheduled_for=timezone.now() + timedelta(days=1))
        published = self._approved("Published item")
        publish_article(actor=self.editor, article=published)
        self.client.force_login(self.writer)
        denied = self.client.post(reverse("editorial:article_list"), {"bulk_action": "unpublish", "article_ids": [scheduled.pk]})
        self.assertEqual(denied.status_code, 403)
        csv_response = self.client.get(reverse("editorial:calendar_csv"))
        self.assertEqual(csv_response["Content-Type"], "text/csv; charset=utf-8")
        content = csv_response.content.decode("utf-8")
        self.assertIn("Scheduled item", content)
        self.assertIn("Published item", content)
        self.assertIn("Desk,Reporter One", content)

    def test_overdue_alert_dismissal_is_per_schedule_and_reappears_after_reschedule(self) -> None:
        article = self._approved("Late item")
        schedule_article(actor=self.editor, article=article, scheduled_for=timezone.now() + timedelta(days=1))
        first_schedule = article.scheduled_for
        self.client.force_login(self.editor)
        early_dismiss = self.client.post(reverse("editorial:overdue_alert_dismiss", args=[article.pk]))
        self.assertEqual(early_dismiss.status_code, 302)
        Article.objects.filter(pk=article.pk).update(scheduled_for=timezone.now() - timedelta(hours=1))
        response = self.client.get(reverse("editorial:overdue_alerts"))
        self.assertEqual(response.context["overdue_alert_count"], 1)
        self.assertContains(response, "Late item")
        self.client.post(reverse("editorial:overdue_alert_dismiss", args=[article.pk]))
        self.assertEqual(self.client.get(reverse("editorial:overdue_alerts")).context["overdue_alert_count"], 0)

        article.refresh_from_db()
        unpublish_article(actor=self.editor, article=article)
        schedule_article(actor=self.editor, article=article, scheduled_for=timezone.now() + timedelta(days=2))
        self.assertNotEqual(article.scheduled_for, first_schedule)
        Article.objects.filter(pk=article.pk).update(scheduled_for=timezone.now() - timedelta(minutes=5))
        self.assertEqual(self.client.get(reverse("editorial:overdue_alerts")).context["overdue_alert_count"], 1)
