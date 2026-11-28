"""Seed demo users, sections, and writer assignments idempotently."""

from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import User
from editorial.models import Section, SectionAssignment

DEMO_ACCOUNTS = [
    ("maya.editor@newsroom.test", "Maya Lin", User.Role.EDITOR, "editor1234"),
    ("omar.editor@newsroom.test", "Omar Patel", User.Role.EDITOR, "editor1234"),
    ("elena.writer@newsroom.test", "Elena Rostova", User.Role.WRITER, "writer1234"),
    ("devon.writer@newsroom.test", "Devon Brooks", User.Role.WRITER, "writer1234"),
]


class Command(BaseCommand):
    help = "Seed demo newsroom accounts, sections, and writer assignments."

    def handle(self, *args, **options) -> None:
        users: dict[str, User] = {}
        created_users = 0
        for email, full_name, role, password in DEMO_ACCOUNTS:
            user, created = User.objects.get_or_create(
                email=email,
                defaults={"full_name": full_name, "role": role},
            )
            if created:
                user.set_password(password)
                user.save()
                created_users += 1
            users[email] = user

        maya = users["maya.editor@newsroom.test"]
        omar = users["omar.editor@newsroom.test"]
        elena = users["elena.writer@newsroom.test"]
        devon = users["devon.writer@newsroom.test"]

        sections_spec = [
            ("Politics", "National policy, elections, and legislative coverage.", maya, False),
            ("Culture", "Books, film, arts criticism, and essays.", omar, False),
            ("Tech", "Software engineering, AI policy, and security.", maya, False),
            ("Print Archive", "Legacy weekend print supplement kept for reference.", omar, True),
        ]

        sections: dict[str, Section] = {}
        created_sections = 0
        for name, description, owner, archived in sections_spec:
            section, created = Section.objects.get_or_create(
                name=name,
                defaults={
                    "description": description,
                    "owning_editor": owner,
                    "is_archived": archived,
                    "archived_at": timezone.now() if archived else None,
                },
            )
            if created:
                created_sections += 1
            sections[name] = section

        assignments_spec = [
            (sections["Politics"], elena, maya),
            (sections["Tech"], elena, maya),
            (sections["Culture"], devon, omar),
            (sections["Tech"], devon, omar),
        ]
        created_assignments = 0
        for section, writer, editor in assignments_spec:
            _, created = SectionAssignment.objects.get_or_create(
                section=section,
                writer=writer,
                defaults={"assigned_by": editor},
            )
            if created:
                created_assignments += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Demo data ready: {created_users} users, {created_sections} sections, "
                f"{created_assignments} assignments created."
            )
        )
