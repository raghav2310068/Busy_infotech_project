"""Seed demo users (editors and writers) idempotently."""

from django.core.management.base import BaseCommand

from accounts.models import User

DEMO_ACCOUNTS = [
    ("maya.editor@newsroom.test", "Maya Lin", User.Role.EDITOR, "editor1234"),
    ("omar.editor@newsroom.test", "Omar Patel", User.Role.EDITOR, "editor1234"),
    ("elena.writer@newsroom.test", "Elena Rostova", User.Role.WRITER, "writer1234"),
    ("devon.writer@newsroom.test", "Devon Brooks", User.Role.WRITER, "writer1234"),
]


class Command(BaseCommand):
    help = "Seed demo newsroom accounts (2 editors, 2 writers)."

    def handle(self, *args, **options) -> None:
        created_count = 0
        for email, full_name, role, password in DEMO_ACCOUNTS:
            user, created = User.objects.get_or_create(
                email=email,
                defaults={"full_name": full_name, "role": role},
            )
            if created:
                user.set_password(password)
                user.save()
                created_count += 1
        self.stdout.write(
            self.style.SUCCESS(
                f"Demo accounts ready ({created_count} created, {len(DEMO_ACCOUNTS)} total)."
            )
        )
