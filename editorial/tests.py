"""Tests for Goals 2 & 5: Sections, archiving, visibility, and writer assignments."""

from django.core.exceptions import PermissionDenied, ValidationError
from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from editorial.models import Section, SectionAssignment
from editorial.services import (
    archive_section,
    assign_writer_to_section,
    create_section,
    remove_writer_from_section,
    restore_section,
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
