"""Transactional domain services and RBAC enforcement for sections, articles, revisions, and timeline."""

from datetime import datetime, timedelta

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError, transaction
from django.db.models import Count, Exists, Max, OuterRef, Q, QuerySet
from django.utils import timezone

from accounts.models import Notification, User
from accounts.permissions import require_authenticated, require_editor

from .models import (
    Article,
    ArticleComment,
    ArticleEvent,
    ArticleRevision,
    ArticleStatus,
    ArticleWriterAssignment,
    OverdueAlertDismissal,
    Section,
    SectionAssignment,
)


def visible_sections_for(user: User, include_archived: bool = False) -> QuerySet[Section]:
    """Return sections the viewer is allowed to see.

    Editors see all non-archived sections (or archived ones too when requested).
    Writers see only active (non-archived) sections they are assigned to.
    """
    require_authenticated(user)
    qs = Section.objects.select_related("owning_editor").prefetch_related("assignments__writer")
    if user.is_editor:
        if include_archived:
            return qs
        return qs.filter(is_archived=False)
    return qs.filter(assignments__writer=user, is_archived=False).distinct()


def require_can_view_section(user: User, section: Section) -> None:
    """Enforce section visibility rules on the server."""
    require_authenticated(user)
    if user.is_editor:
        return
    if section.is_archived:
        raise PermissionDenied("Archived sections are only visible to editors.")
    is_assigned = SectionAssignment.objects.filter(section=section, writer=user).exists()
    if not is_assigned:
        raise PermissionDenied("You are not assigned to this section.")


def is_writer_assigned(user: User, section: Section) -> bool:
    """Return True if the writer is assigned to the given section."""
    return SectionAssignment.objects.filter(section=section, writer=user).exists()


@transaction.atomic
def create_section(
    *,
    actor: User,
    name: str,
    description: str,
    owning_editor: User,
) -> Section:
    """Create a new section (editors only)."""
    require_editor(actor, "Only editors can create sections.")
    if not owning_editor.is_editor:
        raise ValidationError("Owning editor must have the editor role.")
    return Section.objects.create(
        name=name.strip(),
        description=description.strip(),
        owning_editor=owning_editor,
    )


@transaction.atomic
def update_section(
    *,
    actor: User,
    section: Section,
    name: str,
    description: str,
    owning_editor: User,
) -> Section:
    """Update a section's metadata or owning editor (editors only)."""
    require_editor(actor, "Only editors can edit sections.")
    if not owning_editor.is_editor:
        raise ValidationError("Owning editor must have the editor role.")
    section.name = name.strip()
    section.description = description.strip()
    section.owning_editor = owning_editor
    section.save()
    return section


@transaction.atomic
def archive_section(*, actor: User, section: Section) -> Section:
    """Archive a section without deleting its data or articles (editors only)."""
    require_editor(actor, "Only editors can archive sections.")
    if section.is_archived:
        raise ValidationError("This section is already archived.")
    section.is_archived = True
    section.archived_at = timezone.now()
    section.save(update_fields=["is_archived", "archived_at", "updated_at"])
    return section


@transaction.atomic
def restore_section(*, actor: User, section: Section) -> Section:
    """Restore an archived section to active views (editors only)."""
    require_editor(actor, "Only editors can restore sections.")
    if not section.is_archived:
        raise ValidationError("This section is not archived.")
    section.is_archived = False
    section.archived_at = None
    section.save(update_fields=["is_archived", "archived_at", "updated_at"])
    return section


@transaction.atomic
def assign_writer_to_section(*, actor: User, section: Section, writer: User) -> SectionAssignment:
    """Assign a writer to a section (editors only)."""
    require_editor(actor, "Only editors can assign writers to a section.")
    if not writer.is_writer:
        raise ValidationError("Only writer accounts can be assigned to a section.")
    assignment, created = SectionAssignment.objects.get_or_create(
        section=section,
        writer=writer,
        defaults={"assigned_by": actor},
    )
    if not created:
        raise ValidationError(f"{writer.full_name} is already assigned to {section.name}.")
    return assignment


@transaction.atomic
def remove_writer_from_section(*, actor: User, section: Section, writer: User) -> None:
    """Remove a writer's assignment from a section (editors only)."""
    require_editor(actor, "Only editors can remove writers from a section.")
    deleted, _ = SectionAssignment.objects.filter(section=section, writer=writer).delete()
    if deleted == 0:
        raise ValidationError(f"{writer.full_name} is not assigned to {section.name}.")


# ---------------------------------------------------------------------------
# Articles, Lifecycle Rules, Revisions, and Immutable Timeline (Goals 3, 4, 9)
# ---------------------------------------------------------------------------


def visible_articles_for(user: User, include_archived: bool = False) -> QuerySet[Article]:
    """Return articles across every section the viewer can see."""
    require_authenticated(user)
    qs = Article.objects.select_related("section", "author", "approved_by")
    if user.is_editor:
        return qs if include_archived else qs.filter(section__is_archived=False)
    if user.is_writer:
        return qs.filter(
            Q(section__assignments__writer=user)
            | Q(writer_assignments__writer=user)
            | Q(author=user),
            section__is_archived=False,
        ).distinct()
    return qs.none()


def my_articles_for(user: User) -> QuerySet[Article]:
    """Return articles authored by or directly assigned to this writer."""
    require_authenticated(user)
    return (
        Article.objects.select_related("section", "author", "approved_by")
        .filter(Q(author=user) | Q(writer_assignments__writer=user))
        .distinct()
    )


def overdue_articles_for(user: User) -> QuerySet[Article]:
    """Return overdue scheduled articles not dismissed for their current schedule."""
    require_editor(user)
    now = timezone.now()
    dismissed = OverdueAlertDismissal.objects.filter(
        article_id=OuterRef("pk"), scheduled_for=OuterRef("scheduled_for")
    )
    return (
        Article.objects.select_related("section", "author")
        .filter(status=ArticleStatus.SCHEDULED, scheduled_for__lt=now)
        .annotate(alert_dismissed=Exists(dismissed))
        .filter(alert_dismissed=False)
        .order_by("scheduled_for", "id")
    )


@transaction.atomic
def dismiss_overdue_alert(*, actor: User, article: Article) -> None:
    """Dismiss an overdue alert for this schedule only."""
    require_editor(actor)
    if article.status != ArticleStatus.SCHEDULED or not article.scheduled_for:
        raise ValidationError("Only currently scheduled articles have overdue alerts.")
    if article.scheduled_for >= timezone.now():
        raise ValidationError("This article is not overdue.")
    OverdueAlertDismissal.objects.get_or_create(
        article=article,
        scheduled_for=article.scheduled_for,
        defaults={"dismissed_by": actor},
    )


def require_can_view_article(user: User, article: Article) -> None:
    """Enforce article view permissions on the server."""
    require_authenticated(user)
    if user.is_editor:
        return
    if user.is_writer:
        if article.section.is_archived:
            raise PermissionDenied("Articles in archived sections are only visible to editors.")
        if (
            article.author_id == user.id
            or article.writer_assignments.filter(writer_id=user.id).exists()
            or is_writer_assigned(user, article.section)
        ):
            return
    raise PermissionDenied("You do not have permission to view this article.")


def require_can_create_article(user: User, section: Section) -> None:
    """Enforce that only editors or writers assigned to an active section may create articles."""
    require_authenticated(user)
    if section.is_archived:
        raise ValidationError("Cannot create articles in an archived section.")
    if user.is_editor:
        return
    if user.is_writer and is_writer_assigned(user, section):
        return
    raise PermissionDenied("Only assigned writers or editors can create articles in this section.")


@transaction.atomic
def assign_writer_to_article(*, actor: User, article: Article, writer: User) -> ArticleWriterAssignment:
    """Assign a section writer to an article, enforcing a maximum of two writers."""
    require_editor(actor)
    locked_article = Article.objects.select_for_update().get(pk=article.pk)
    if not writer.is_writer:
        raise ValidationError("Only writers can be assigned to an article.")
    if writer.pk == locked_article.author_id:
        raise ValidationError("The primary author is listed separately and does not use an assignee slot.")
    if not is_writer_assigned(writer, locked_article.section):
        raise ValidationError("Assign the writer to this section before assigning them to an article.")
    existing = ArticleWriterAssignment.objects.filter(article=locked_article, writer=writer).first()
    if existing:
        return existing
    assigned = list(
        ArticleWriterAssignment.objects.filter(article=locked_article).values_list("slot", flat=True)
    )
    available_slots = set(ArticleWriterAssignment.Slot.values) - set(assigned)
    if not available_slots:
        raise ValidationError("An article can have at most two assigned writers.")
    slot = min(available_slots)
    try:
        with transaction.atomic():
            assignment = ArticleWriterAssignment.objects.create(
                article=locked_article,
                writer=writer,
                assigned_by=actor,
                slot=slot,
            )
    except IntegrityError as exc:
        raise ValidationError("An article can have at most two assigned writers.") from exc
    _record_event(
        article=locked_article,
        actor=actor,
        event_type=ArticleEvent.EventType.WRITER_ASSIGNED,
        note=f"{writer.full_name} assigned as writer {slot}.",
    )
    Notification.objects.create(
        recipient=writer,
        message=f'You were assigned to the article "{locked_article.title}".',
        url=f"/articles/{locked_article.pk}/",
    )
    return assignment


@transaction.atomic
def remove_writer_from_article(*, actor: User, article: Article, writer: User) -> None:
    """Remove an additional assigned writer without changing primary authorship."""
    require_editor(actor)
    if article.author_id == writer.id:
        raise ValidationError("The primary author is not an additional article assignee.")
    assignment = ArticleWriterAssignment.objects.filter(article=article, writer=writer).first()
    if not assignment:
        raise ValidationError("This writer is not assigned to the article.")
    assignment.delete()
    _record_event(
        article=article,
        actor=actor,
        event_type=ArticleEvent.EventType.WRITER_UNASSIGNED,
        note=f"{writer.full_name} removed from the article.",
    )


def require_can_edit_article(user: User, article: Article) -> None:
    """Editors can edit all articles; writers can edit articles assigned to them."""
    require_authenticated(user)
    if user.is_editor:
        return
    if user.is_writer and (
        article.author_id == user.id
        or article.writer_assignments.filter(writer_id=user.id).exists()
    ):
        if article.section.is_archived:
            raise PermissionDenied("Articles in archived sections cannot be modified by writers.")
        return
    raise PermissionDenied("You can only edit articles assigned to you.")


def _require_can_edit_revision(user: User, revision: ArticleRevision) -> None:
    """Enforce that editors, the article author, or the revision creator can edit a revision."""
    require_authenticated(user)
    if user.is_editor:
        return
    if user.is_writer and (
        user.id == revision.created_by_id
        or user.id == revision.article.author_id
        or revision.article.writer_assignments.filter(writer_id=user.id).exists()
    ):
        if revision.article.section.is_archived:
            raise PermissionDenied("Revisions in archived sections cannot be modified by writers.")
        return
    raise PermissionDenied("You do not have permission to modify this revision.")


def _validate_non_empty_content(title: str, body: str) -> tuple[str, str]:
    clean_title = (title or "").strip()
    clean_body = (body or "").strip()
    if not clean_title:
        raise ValidationError("Article title is required.")
    if not clean_body:
        raise ValidationError("Article body is required.")
    return clean_title, clean_body


def _validate_future_schedule_time(scheduled_for: datetime | None) -> datetime:
    if scheduled_for is None:
        raise ValidationError("A future publish date and time is required to schedule.")
    if timezone.is_naive(scheduled_for):
        scheduled_for = timezone.make_aware(scheduled_for, timezone.get_current_timezone())
    if scheduled_for <= timezone.now():
        raise ValidationError("Scheduled publish time must be in the future.")
    return scheduled_for


def _record_event(
    *,
    article: Article,
    actor: User,
    event_type: str,
    old_status: str = "",
    new_status: str = "",
    note: str = "",
    revision: ArticleRevision | None = None,
) -> ArticleEvent:
    return ArticleEvent.objects.create(
        article=article,
        revision=revision,
        actor=actor,
        event_type=event_type,
        old_status=old_status,
        new_status=new_status,
        note=note,
    )


@transaction.atomic
def create_article(*, actor: User, section: Section, title: str, body: str) -> Article:
    """Create a new article in Draft status and record its creation event."""
    require_can_create_article(actor, section)
    clean_title, clean_body = _validate_non_empty_content(title, body)
    article = Article.objects.create(
        section=section,
        author=actor,
        title=clean_title,
        body=clean_body,
        status=ArticleStatus.DRAFT,
    )
    _record_event(
        article=article,
        actor=actor,
        event_type=ArticleEvent.EventType.CREATED,
        new_status=ArticleStatus.DRAFT,
        note=f'Created in section "{section.name}".',
    )
    return article


@transaction.atomic
def edit_article(*, actor: User, article: Article, title: str, body: str) -> Article:
    """Edit an unpublished article; editing Approved or Scheduled reverts it to In Review."""
    require_can_edit_article(actor, article)
    if article.status == ArticleStatus.PUBLISHED:
        raise ValidationError(
            "Published articles cannot be edited directly. Open a new revision instead."
        )
    clean_title, clean_body = _validate_non_empty_content(title, body)
    if clean_title == article.title and clean_body == article.body:
        return article

    old_status = article.status
    article.title = clean_title
    article.body = clean_body
    if old_status in {ArticleStatus.APPROVED, ArticleStatus.SCHEDULED}:
        article.status = ArticleStatus.IN_REVIEW
        article.scheduled_for = None
        article.approved_by = None
        article.approved_at = None
        note = "Content edited; returned to In Review for re-approval."
    else:
        note = "Content updated."
    article.save()

    _record_event(
        article=article,
        actor=actor,
        event_type=ArticleEvent.EventType.CONTENT_EDITED,
        old_status=old_status,
        new_status=article.status,
        note=note,
    )
    return article


@transaction.atomic
def submit_article(*, actor: User, article: Article) -> Article:
    """Submit a Draft article for editorial review (Draft -> In Review)."""
    require_can_edit_article(actor, article)
    if article.status != ArticleStatus.DRAFT:
        raise ValidationError(
            f"Only Draft articles can be submitted for review (current status: {article.get_status_display()})."
        )
    article.status = ArticleStatus.IN_REVIEW
    article.save(update_fields=["status", "updated_at"])
    _record_event(
        article=article,
        actor=actor,
        event_type=ArticleEvent.EventType.STATUS_CHANGED,
        old_status=ArticleStatus.DRAFT,
        new_status=ArticleStatus.IN_REVIEW,
        note="Submitted for editorial review.",
    )
    return article


@transaction.atomic
def approve_article(*, actor: User, article: Article) -> Article:
    """Approve an In Review article (editors only; author may never approve own work)."""
    require_editor(actor, "Only editors can approve articles.")
    if actor.id == article.author_id:
        raise PermissionDenied("The author of an article may never approve their own work.")
    if article.status != ArticleStatus.IN_REVIEW:
        raise ValidationError(
            f"Only articles In Review can be approved (current status: {article.get_status_display()})."
        )
    now = timezone.now()
    article.status = ArticleStatus.APPROVED
    article.approved_by = actor
    article.approved_at = now
    article.save(update_fields=["status", "approved_by", "approved_at", "updated_at"])
    _record_event(
        article=article,
        actor=actor,
        event_type=ArticleEvent.EventType.STATUS_CHANGED,
        old_status=ArticleStatus.IN_REVIEW,
        new_status=ArticleStatus.APPROVED,
        note="Approved by editor.",
    )
    return article


@transaction.atomic
def schedule_article(*, actor: User, article: Article, scheduled_for: datetime | None) -> Article:
    """Schedule an Approved article for a future publish time (editors only)."""
    require_editor(actor, "Only editors can schedule articles.")
    if article.status != ArticleStatus.APPROVED:
        raise ValidationError(
            f"Only Approved articles can be scheduled (current status: {article.get_status_display()})."
        )
    target_time = _validate_future_schedule_time(scheduled_for)
    article.status = ArticleStatus.SCHEDULED
    article.scheduled_for = target_time
    article.save(update_fields=["status", "scheduled_for", "updated_at"])
    _record_event(
        article=article,
        actor=actor,
        event_type=ArticleEvent.EventType.STATUS_CHANGED,
        old_status=ArticleStatus.APPROVED,
        new_status=ArticleStatus.SCHEDULED,
        note=f"Scheduled to publish at {timezone.localtime(target_time).strftime('%Y-%m-%d %H:%M IST')}.",
    )
    return article


@transaction.atomic
def publish_article(*, actor: User, article: Article) -> Article:
    """Publish an Approved or Scheduled article immediately (editors only)."""
    require_editor(actor, "Only editors can publish articles.")
    if article.status not in {ArticleStatus.APPROVED, ArticleStatus.SCHEDULED}:
        raise ValidationError(
            f"Only Approved or Scheduled articles can be published (current status: {article.get_status_display()})."
        )
    old_status = article.status
    now = timezone.now()
    article.status = ArticleStatus.PUBLISHED
    article.published_at = now
    article.scheduled_for = None
    article.save(update_fields=["status", "published_at", "scheduled_for", "updated_at"])
    _record_event(
        article=article,
        actor=actor,
        event_type=ArticleEvent.EventType.STATUS_CHANGED,
        old_status=old_status,
        new_status=ArticleStatus.PUBLISHED,
        note="Published live.",
    )
    return article


@transaction.atomic
def unpublish_article(*, actor: User, article: Article) -> Article:
    """Unpublish a Scheduled or Published article back to Approved (editors only)."""
    require_editor(actor, "Only editors can unpublish articles.")
    if article.status not in {ArticleStatus.SCHEDULED, ArticleStatus.PUBLISHED}:
        raise ValidationError(
            f"Only Scheduled or Published articles can be unpublished (current status: {article.get_status_display()})."
        )
    old_status = article.status
    article.status = ArticleStatus.APPROVED
    article.scheduled_for = None
    article.published_at = None
    article.save(update_fields=["status", "scheduled_for", "published_at", "updated_at"])
    _record_event(
        article=article,
        actor=actor,
        event_type=ArticleEvent.EventType.STATUS_CHANGED,
        old_status=old_status,
        new_status=ArticleStatus.APPROVED,
        note="Unpublished back to Approved.",
    )
    return article


@transaction.atomic
def open_revision(
    *,
    actor: User,
    article: Article,
    title: str | None = None,
    body: str | None = None,
) -> ArticleRevision:
    """Open a new post-publish revision starting in Draft status."""
    require_can_edit_article(actor, article)
    if article.status != ArticleStatus.PUBLISHED:
        raise ValidationError("Revisions can only be opened on Published articles.")
    if article.active_revision is not None:
        raise ValidationError(
            "An open revision already exists for this article. Complete or publish it first."
        )
    clean_title, clean_body = _validate_non_empty_content(
        article.title if title is None else title,
        article.body if body is None else body,
    )
    max_num = article.revisions.aggregate(max_num=Max("revision_number"))["max_num"] or 0
    next_number = max_num + 1
    revision = ArticleRevision.objects.create(
        article=article,
        revision_number=next_number,
        created_by=actor,
        title=clean_title,
        body=clean_body,
        status=ArticleStatus.DRAFT,
    )
    _record_event(
        article=article,
        revision=revision,
        actor=actor,
        event_type=ArticleEvent.EventType.REVISION_OPENED,
        new_status=ArticleStatus.DRAFT,
        note=f"Opened Revision #{next_number}.",
    )
    return revision


@transaction.atomic
def edit_revision(
    *,
    actor: User,
    revision: ArticleRevision,
    title: str,
    body: str,
) -> ArticleRevision:
    """Edit an open revision; editing Approved or Scheduled sends the revision back to In Review."""
    _require_can_edit_revision(actor, revision)
    if revision.status == ArticleStatus.PUBLISHED:
        raise ValidationError("Published revisions cannot be edited.")
    clean_title, clean_body = _validate_non_empty_content(title, body)
    if clean_title == revision.title and clean_body == revision.body:
        return revision

    old_status = revision.status
    revision.title = clean_title
    revision.body = clean_body
    if old_status in {ArticleStatus.APPROVED, ArticleStatus.SCHEDULED}:
        revision.status = ArticleStatus.IN_REVIEW
        revision.scheduled_for = None
        revision.approved_by = None
        revision.approved_at = None
        note = f"Revision #{revision.revision_number} content edited; returned to In Review."
    else:
        note = f"Revision #{revision.revision_number} content updated."
    revision.save()

    _record_event(
        article=revision.article,
        revision=revision,
        actor=actor,
        event_type=ArticleEvent.EventType.REVISION_EDITED,
        old_status=old_status,
        new_status=revision.status,
        note=note,
    )
    return revision


@transaction.atomic
def submit_revision(*, actor: User, revision: ArticleRevision) -> ArticleRevision:
    """Submit a Draft revision for review (Draft -> In Review)."""
    _require_can_edit_revision(actor, revision)
    if revision.status != ArticleStatus.DRAFT:
        raise ValidationError(
            f"Only Draft revisions can be submitted for review (current status: {revision.get_status_display()})."
        )
    revision.status = ArticleStatus.IN_REVIEW
    revision.save(update_fields=["status", "updated_at"])
    _record_event(
        article=revision.article,
        revision=revision,
        actor=actor,
        event_type=ArticleEvent.EventType.REVISION_STATUS_CHANGED,
        old_status=ArticleStatus.DRAFT,
        new_status=ArticleStatus.IN_REVIEW,
        note=f"Revision #{revision.revision_number} submitted for review.",
    )
    return revision


@transaction.atomic
def approve_revision(*, actor: User, revision: ArticleRevision) -> ArticleRevision:
    """Approve an In Review revision (editors only; creator may not approve own revision)."""
    require_editor(actor, "Only editors can approve revisions.")
    if actor.id == revision.created_by_id:
        raise PermissionDenied("You may never approve your own revision.")
    if revision.status != ArticleStatus.IN_REVIEW:
        raise ValidationError(
            f"Only revisions In Review can be approved (current status: {revision.get_status_display()})."
        )
    now = timezone.now()
    revision.status = ArticleStatus.APPROVED
    revision.approved_by = actor
    revision.approved_at = now
    revision.save(update_fields=["status", "approved_by", "approved_at", "updated_at"])
    _record_event(
        article=revision.article,
        revision=revision,
        actor=actor,
        event_type=ArticleEvent.EventType.REVISION_STATUS_CHANGED,
        old_status=ArticleStatus.IN_REVIEW,
        new_status=ArticleStatus.APPROVED,
        note=f"Revision #{revision.revision_number} approved.",
    )
    return revision


@transaction.atomic
def schedule_revision(
    *,
    actor: User,
    revision: ArticleRevision,
    scheduled_for: datetime | None,
) -> ArticleRevision:
    """Schedule an Approved revision for a future publish time (editors only)."""
    require_editor(actor, "Only editors can schedule revisions.")
    if revision.status != ArticleStatus.APPROVED:
        raise ValidationError(
            f"Only Approved revisions can be scheduled (current status: {revision.get_status_display()})."
        )
    target_time = _validate_future_schedule_time(scheduled_for)
    revision.status = ArticleStatus.SCHEDULED
    revision.scheduled_for = target_time
    revision.save(update_fields=["status", "scheduled_for", "updated_at"])
    _record_event(
        article=revision.article,
        revision=revision,
        actor=actor,
        event_type=ArticleEvent.EventType.REVISION_STATUS_CHANGED,
        old_status=ArticleStatus.APPROVED,
        new_status=ArticleStatus.SCHEDULED,
        note=f"Revision #{revision.revision_number} scheduled for {timezone.localtime(target_time).strftime('%Y-%m-%d %H:%M IST')}.",
    )
    return revision


@transaction.atomic
def unpublish_revision(*, actor: User, revision: ArticleRevision) -> ArticleRevision:
    """Unschedule a Scheduled revision back to Approved (editors only)."""
    require_editor(actor, "Only editors can unpublish revisions.")
    if revision.status != ArticleStatus.SCHEDULED:
        raise ValidationError(
            f"Only Scheduled revisions can be returned to Approved (current status: {revision.get_status_display()})."
        )
    revision.status = ArticleStatus.APPROVED
    revision.scheduled_for = None
    revision.save(update_fields=["status", "scheduled_for", "updated_at"])
    _record_event(
        article=revision.article,
        revision=revision,
        actor=actor,
        event_type=ArticleEvent.EventType.REVISION_STATUS_CHANGED,
        old_status=ArticleStatus.SCHEDULED,
        new_status=ArticleStatus.APPROVED,
        note=f"Revision #{revision.revision_number} unscheduled back to Approved.",
    )
    return revision


@transaction.atomic
def publish_revision(*, actor: User, revision: ArticleRevision) -> ArticleRevision:
    """Publish an Approved/Scheduled revision, replacing the live article's title and body."""
    require_editor(actor, "Only editors can publish revisions.")
    if revision.status not in {ArticleStatus.APPROVED, ArticleStatus.SCHEDULED}:
        raise ValidationError(
            f"Only Approved or Scheduled revisions can be published (current status: {revision.get_status_display()})."
        )
    old_status = revision.status
    now = timezone.now()
    revision.status = ArticleStatus.PUBLISHED
    revision.published_at = now
    revision.scheduled_for = None
    revision.save(update_fields=["status", "published_at", "scheduled_for", "updated_at"])

    article = revision.article
    article.title = revision.title
    article.body = revision.body
    article.save(update_fields=["title", "body", "updated_at"])

    _record_event(
        article=article,
        revision=revision,
        actor=actor,
        event_type=ArticleEvent.EventType.REVISION_PUBLISHED,
        old_status=old_status,
        new_status=ArticleStatus.PUBLISHED,
        note=f"Revision #{revision.revision_number} published and replaced live article content.",
    )
    return revision


@transaction.atomic
def add_article_comment(*, actor: User, article: Article, body: str) -> ArticleComment:
    """Append an immutable comment to an article's timeline."""
    require_can_view_article(actor, article)
    clean_body = (body or "").strip()
    if not clean_body:
        raise ValidationError("Comment body cannot be empty.")
    return ArticleComment.objects.create(
        article=article,
        author=actor,
        body=clean_body,
    )


def article_timeline(article: Article) -> list[dict]:
    """Return chronological immutable timeline entries combining events and comments."""
    entries: list[dict] = []
    for event in article.events.select_related("actor", "revision").all():
        entries.append(
            {
                "kind": "event",
                "created_at": event.created_at,
                "actor": event.actor,
                "event": event,
            }
        )
    for comment in article.comments.select_related("author").all():
        entries.append(
            {
                "kind": "comment",
                "created_at": comment.created_at,
                "actor": comment.author,
                "comment": comment,
            }
        )
    entries.sort(key=lambda item: item["created_at"])
    return entries


def dashboard_metrics_for(user: User) -> dict:
    """Compute Goal 8 dashboard headline counts, breakdowns, and 8-week chart data."""
    require_authenticated(user)
    articles = visible_articles_for(user)
    total_articles = articles.count()

    now = timezone.now()
    week_start = (now - timedelta(days=now.weekday())).replace(
        hour=0, minute=0, second=0, microsecond=0
    )
    week_end = week_start + timedelta(days=7)

    raw_status_counts = {
        row["status"]: row["total"]
        for row in articles.values("status").annotate(total=Count("id"))
    }
    status_breakdown = [
        {
            "key": value,
            "label": label,
            "count": raw_status_counts.get(value, 0),
            "pct": round((raw_status_counts.get(value, 0) / total_articles) * 100)
            if total_articles
            else 0,
        }
        for value, label in ArticleStatus.choices
    ]

    visible_sections = visible_sections_for(user, include_archived=False)
    section_counts_map = {
        row["section_id"]: row["total"]
        for row in articles.values("section_id").annotate(total=Count("id"))
    }
    section_breakdown = [
        {
            "section": section,
            "count": section_counts_map.get(section.id, 0),
            "pct": round((section_counts_map.get(section.id, 0) / total_articles) * 100)
            if total_articles
            else 0,
        }
        for section in visible_sections
    ]
    section_breakdown.sort(key=lambda item: (-item["count"], item["section"].name))

    week_buckets = [week_start - timedelta(weeks=offset) for offset in range(7, -1, -1)]
    earliest_week = week_buckets[0]
    published_timestamps = articles.filter(
        status=ArticleStatus.PUBLISHED,
        published_at__gte=earliest_week,
        published_at__lt=week_end,
    ).values_list("published_at", flat=True)

    weekly_counts = {bucket.date(): 0 for bucket in week_buckets}
    for ts in published_timestamps:
        if ts is None:
            continue
        ts_week = (ts - timedelta(days=ts.weekday())).date()
        if ts_week in weekly_counts:
            weekly_counts[ts_week] += 1

    chart_labels = [bucket.strftime("%b %d") for bucket in week_buckets]
    chart_counts = [weekly_counts[bucket.date()] for bucket in week_buckets]

    review_queue = articles.filter(status=ArticleStatus.IN_REVIEW).order_by("-updated_at")[:5]
    upcoming_scheduled = articles.filter(status=ArticleStatus.SCHEDULED).order_by(
        "scheduled_for", "-updated_at"
    )[:5]
    recent_events = (
        ArticleEvent.objects.select_related("article", "actor")
        .filter(article__in=articles)
        .order_by("-created_at", "-id")[:6]
    )

    return {
        "total_articles": total_articles,
        "in_review_count": raw_status_counts.get(ArticleStatus.IN_REVIEW, 0),
        "scheduled_this_week_count": articles.filter(
            status=ArticleStatus.SCHEDULED,
            scheduled_for__gte=week_start,
            scheduled_for__lt=week_end,
        ).count(),
        "published_this_week_count": articles.filter(
            status=ArticleStatus.PUBLISHED,
            published_at__gte=week_start,
            published_at__lt=week_end,
        ).count(),
        "open_drafts_count": raw_status_counts.get(ArticleStatus.DRAFT, 0),
        "status_breakdown": status_breakdown,
        "section_breakdown": section_breakdown,
        "chart_labels": chart_labels,
        "chart_counts": chart_counts,
        "review_queue": review_queue,
        "upcoming_scheduled": upcoming_scheduled,
        "recent_events": recent_events,
    }
