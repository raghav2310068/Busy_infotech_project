"""Seed demo users, sections, writer assignments, and sample articles idempotently."""

from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import User
from editorial.models import Article, ArticleEvent, ArticleStatus, Section, SectionAssignment
from editorial.services import (
    add_article_comment,
    approve_article,
    create_article,
    open_revision,
    publish_article,
    schedule_article,
    submit_article,
)

DEMO_ACCOUNTS = [
    ("maya.editor@newsroom.test", "Maya Lin", User.Role.EDITOR, "editor1234"),
    ("omar.editor@newsroom.test", "Omar Patel", User.Role.EDITOR, "editor1234"),
    ("elena.writer@newsroom.test", "Elena Rostova", User.Role.WRITER, "writer1234"),
    ("devon.writer@newsroom.test", "Devon Brooks", User.Role.WRITER, "writer1234"),
]


class Command(BaseCommand):
    help = "Seed demo newsroom accounts, sections, assignments, and sample articles."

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

        created_articles = 0
        if not Article.objects.exists():
            draft_art = create_article(
                actor=elena,
                section=sections["Politics"],
                title="Municipal Transit Funding Enters Final Committee Markup",
                body=(
                    "City council members spent three hours Thursday debating the capital split "
                    "between bus rapid transit corridors and regional rail maintenance.\n\n"
                    "Final amendments are due before Tuesday's floor vote."
                ),
            )
            add_article_comment(
                actor=elena,
                article=draft_art,
                body="Pulling updated budget figures from the clerk's office before submitting.",
            )

            review_art = create_article(
                actor=devon,
                section=sections["Culture"],
                title="Why Small Independent Bookstores Are Doubling Down on Print Zines",
                body=(
                    "Across four neighborhoods, independent booksellers report steady demand for "
                    "hand-numbered essays, local photography monographs, and neighborhood print zines."
                ),
            )
            submit_article(actor=devon, article=review_art)
            add_article_comment(
                actor=devon,
                article=review_art,
                body="Ready for desk review — quotes from all three shop owners verified.",
            )

            scheduled_art = create_article(
                actor=elena,
                section=sections["Tech"],
                title="Inside the New Open-Source Browser Sandbox Standards",
                body=(
                    "Browser vendors are converging on stricter process isolation defaults for "
                    "third-party extensions while reducing memory overhead on low-power laptops."
                ),
            )
            submit_article(actor=elena, article=scheduled_art)
            approve_article(actor=maya, article=scheduled_art)
            schedule_article(
                actor=maya,
                article=scheduled_art,
                scheduled_for=timezone.now() + timedelta(days=2),
            )

            published_art = create_article(
                actor=devon,
                section=sections["Tech"],
                title="What Municipal Fiber Networks Learned From Year One",
                body=(
                    "A year after launch, three mid-sized cities published reliability metrics "
                    "showing lower residential latency and transparent maintenance windows."
                ),
            )
            submit_article(actor=devon, article=published_art)
            approve_article(actor=omar, article=published_art)
            publish_article(actor=omar, article=published_art)
            open_revision(
                actor=devon,
                article=published_art,
                title="What Municipal Fiber Networks Learned From Year One (Updated)",
                body=published_art.body
                + "\n\nCorrection note: Added Q4 subscriber counts from the public utility filing.",
            )

            overdue_art = create_article(
                actor=elena,
                section=sections["Politics"],
                title="Overdue Demo: Council Budget Vote",
                body="This seeded item demonstrates the editor overdue alert and dismissal workflow.",
            )
            submit_article(actor=elena, article=overdue_art)
            approve_article(actor=maya, article=overdue_art)
            overdue_time = timezone.now() - timedelta(hours=2)
            Article.objects.filter(pk=overdue_art.pk).update(
                status=ArticleStatus.SCHEDULED,
                scheduled_for=overdue_time,
            )
            ArticleEvent.objects.create(
                article=overdue_art,
                actor=maya,
                event_type=ArticleEvent.EventType.STATUS_CHANGED,
                old_status=ArticleStatus.APPROVED,
                new_status=ArticleStatus.SCHEDULED,
                note=f"Demo fixture: scheduled for {overdue_time.isoformat()} to demonstrate overdue alerts.",
            )
            created_articles = 5

        self.stdout.write(
            self.style.SUCCESS(
                f"Demo data ready: {created_users} users, {created_sections} sections, "
                f"{created_assignments} assignments, {created_articles} articles created."
            )
        )
