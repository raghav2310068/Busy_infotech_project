"""Tests for Goal 1: email authentication and server-enforced roles."""

from django.core.exceptions import PermissionDenied
from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from accounts.permissions import require_editor


class AccountsAndRolesTests(TestCase):
    def setUp(self) -> None:
        self.editor = User.objects.create_user(
            email="editor@newsroom.test",
            password="StrongPassword123!",
            full_name="Maya Lin",
            role=User.Role.EDITOR,
        )
        self.writer = User.objects.create_user(
            email="writer@newsroom.test",
            password="StrongPassword123!",
            full_name="Elena Rostova",
            role=User.Role.WRITER,
        )
        self.admin = User.objects.create_superuser(
            email="admin@newsroom.test",
            password="StrongPassword123!",
            full_name="Site Admin",
        )

    def test_deployment_health_check_uses_database(self) -> None:
        response = self.client.get("/healthz")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content, b"ok")

    def test_role_properties(self) -> None:
        self.assertTrue(self.editor.is_editor)
        self.assertFalse(self.editor.is_writer)
        self.assertFalse(self.editor.is_admin)
        self.assertTrue(self.writer.is_writer)
        self.assertFalse(self.writer.is_editor)
        self.assertFalse(self.writer.is_admin)
        self.assertTrue(self.admin.is_admin)
        self.assertFalse(self.admin.is_editor)
        self.assertFalse(self.admin.is_writer)
        self.assertEqual(self.admin.role, User.Role.ADMIN)

    def test_email_login_success_and_failure(self) -> None:
        bad = self.client.post(
            reverse("accounts:login"),
            {"username": "writer@newsroom.test", "password": "wrong"},
        )
        self.assertEqual(bad.status_code, 200)
        self.assertFalse(bad.wsgi_request.user.is_authenticated)

        good = self.client.post(
            reverse("accounts:login"),
            {"username": "writer@newsroom.test", "password": "StrongPassword123!"},
        )
        self.assertRedirects(good, reverse("home"))

    def test_signup_forces_writer_role_even_if_editor_submitted(self) -> None:
        response = self.client.post(
            reverse("accounts:signup"),
            {
                "full_name": "New Writer",
                "email": "new@newsroom.test",
                "role": User.Role.EDITOR,
                "password1": "ComplexPass987!",
                "password2": "ComplexPass987!",
            },
        )
        self.assertRedirects(response, reverse("home"))
        created = User.objects.get(email="new@newsroom.test")
        self.assertEqual(created.role, User.Role.WRITER)

    def test_team_route_enforces_editor_role_on_server(self) -> None:
        anon_resp = self.client.get(reverse("accounts:team"))
        self.assertRedirects(anon_resp, f"{reverse('accounts:login')}?next={reverse('accounts:team')}")

        self.client.force_login(self.writer)
        writer_resp = self.client.get(reverse("accounts:team"))
        self.assertEqual(writer_resp.status_code, 403)

        self.client.force_login(self.admin)
        admin_resp = self.client.get(reverse("accounts:team"))
        self.assertEqual(admin_resp.status_code, 403)

        self.client.force_login(self.editor)
        editor_resp = self.client.get(reverse("accounts:team"))
        self.assertEqual(editor_resp.status_code, 200)
        self.assertContains(editor_resp, "Maya Lin")
        self.assertContains(editor_resp, "Elena Rostova")

    def test_require_editor_helper(self) -> None:
        with self.assertRaises(PermissionDenied):
            require_editor(self.writer)
        with self.assertRaises(PermissionDenied):
            require_editor(self.admin)
        require_editor(self.editor)

    def test_signup_forces_writer_role_even_if_admin_submitted(self) -> None:
        response = self.client.post(
            reverse("accounts:signup"),
            {
                "full_name": "Attempted Admin",
                "email": "attempted-admin@newsroom.test",
                "role": User.Role.ADMIN,
                "password1": "ComplexPass987!",
                "password2": "ComplexPass987!",
            },
        )
        self.assertRedirects(response, reverse("home"))
        created = User.objects.get(email="attempted-admin@newsroom.test")
        self.assertEqual(created.role, User.Role.WRITER)
