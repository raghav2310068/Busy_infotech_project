"""Editorial domain models: Sections, assignments, articles, revisions, and immutable timeline."""

from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.db import models


class Section(models.Model):
    """Newsroom section owned by one editor with many assigned writers."""

    name = models.CharField(max_length=120, unique=True)
    description = models.TextField(blank=True)
    owning_editor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="owned_sections",
        limit_choices_to={"role": "editor"},
    )
    assigned_writers = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        through="SectionAssignment",
        through_fields=("section", "writer"),
        related_name="assigned_sections",
        blank=True,
    )
    is_archived = models.BooleanField(default=False, db_index=True)
    archived_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class SectionAssignment(models.Model):
    """Many-to-many join between sections and writers with assignment audit metadata."""

    section = models.ForeignKey(
        Section,
        on_delete=models.CASCADE,
        related_name="assignments",
    )
    writer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="section_assignments",
        limit_choices_to={"role": "writer"},
    )
    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="section_assignments_made",
    )
    assigned_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["writer__full_name", "writer__email"]
        constraints = [
            models.UniqueConstraint(
                fields=["section", "writer"],
                name="unique_section_writer_assignment",
            )
        ]

    def __str__(self) -> str:
        return f"{self.writer.full_name} -> {self.section.name}"


class ArticleStatus(models.TextChoices):
    """Lifecycle states shared by articles and post-publish revisions."""

    DRAFT = "draft", "Draft"
    IN_REVIEW = "in_review", "In Review"
    APPROVED = "approved", "Approved"
    SCHEDULED = "scheduled", "Scheduled"
    PUBLISHED = "published", "Published"


class Article(models.Model):
    """Editorial article with a primary author and up to two additional assigned writers."""

    section = models.ForeignKey(
        Section,
        on_delete=models.PROTECT,
        related_name="articles",
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="articles",
    )
    assigned_writers = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        through="ArticleWriterAssignment",
        through_fields=("article", "writer"),
        related_name="assigned_articles",
        blank=True,
    )
    title = models.CharField(max_length=255)
    body = models.TextField()
    status = models.CharField(
        max_length=20,
        choices=ArticleStatus.choices,
        default=ArticleStatus.DRAFT,
        db_index=True,
    )
    scheduled_for = models.DateTimeField(null=True, blank=True, db_index=True)
    published_at = models.DateTimeField(null=True, blank=True, db_index=True)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_articles",
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True, db_index=True)

    class Meta:
        ordering = ["-updated_at", "-id"]

    def __str__(self) -> str:
        return f"{self.title} ({self.get_status_display()})"

    @property
    def publish_time(self):
        """Return the live publish timestamp or scheduled target time."""
        if self.status == ArticleStatus.PUBLISHED:
            return self.published_at
        if self.status == ArticleStatus.SCHEDULED:
            return self.scheduled_for
        return None

    @property
    def active_revision(self):
        """Return the open (non-published) revision for this article, if any."""
        return self.revisions.exclude(status=ArticleStatus.PUBLISHED).first()


class ArticleWriterAssignment(models.Model):
    """Additional writer assigned to an article; unique slots cap assignees at two."""

    class Slot(models.IntegerChoices):
        FIRST = 1, "Writer 1"
        SECOND = 2, "Writer 2"

    article = models.ForeignKey(Article, on_delete=models.CASCADE, related_name="writer_assignments")
    writer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="article_writer_assignments",
        limit_choices_to={"role": "writer"},
    )
    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="article_assignments_made",
    )
    slot = models.PositiveSmallIntegerField(choices=Slot.choices)
    assigned_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["slot"]
        constraints = [
            models.UniqueConstraint(fields=["article", "writer"], name="unique_article_writer_assignment"),
            models.UniqueConstraint(fields=["article", "slot"], name="unique_article_writer_slot"),
            models.CheckConstraint(condition=models.Q(slot__in=[1, 2]), name="article_writer_slot_one_or_two"),
        ]

    def __str__(self) -> str:
        return f"{self.writer.full_name} -> {self.article.title}"


class ArticleRevision(models.Model):
    """Post-publish revision following its own Draft -> Published lifecycle."""

    article = models.ForeignKey(
        Article,
        on_delete=models.CASCADE,
        related_name="revisions",
    )
    revision_number = models.PositiveIntegerField()
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_revisions",
    )
    title = models.CharField(max_length=255)
    body = models.TextField()
    status = models.CharField(
        max_length=20,
        choices=ArticleStatus.choices,
        default=ArticleStatus.DRAFT,
        db_index=True,
    )
    scheduled_for = models.DateTimeField(null=True, blank=True)
    published_at = models.DateTimeField(null=True, blank=True)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_revisions",
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-revision_number", "-id"]
        constraints = [
            models.UniqueConstraint(
                fields=["article", "revision_number"],
                name="unique_article_revision_number",
            )
        ]

    def __str__(self) -> str:
        return f"{self.article.title} — Rev {self.revision_number} ({self.get_status_display()})"


class ImmutableHistoryQuerySet(models.QuerySet):
    """QuerySet that prevents bulk updates or deletes on immutable audit records."""

    def update(self, **kwargs):
        raise PermissionDenied("Timeline history cannot be modified after creation.")

    def delete(self):
        raise PermissionDenied("Timeline history cannot be deleted.")


class ImmutableHistoryMixin(models.Model):
    """Abstract base enforcing append-only behavior on timeline events and comments."""

    objects = ImmutableHistoryQuerySet.as_manager()

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise PermissionDenied("Timeline history cannot be modified after creation.")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise PermissionDenied("Timeline history cannot be deleted.")


class ArticleEvent(ImmutableHistoryMixin):
    """Append-only audit record for article creation, transitions, edits, and revisions."""

    class EventType(models.TextChoices):
        CREATED = "created", "Article Created"
        STATUS_CHANGED = "status_changed", "Status Changed"
        CONTENT_EDITED = "content_edited", "Content Edited"
        REVISION_OPENED = "revision_opened", "Revision Opened"
        REVISION_STATUS_CHANGED = "revision_status_changed", "Revision Status Changed"
        REVISION_EDITED = "revision_edited", "Revision Edited"
        REVISION_PUBLISHED = "revision_published", "Revision Published"
        WRITER_ASSIGNED = "writer_assigned", "Writer Assigned"
        WRITER_UNASSIGNED = "writer_unassigned", "Writer Unassigned"

    article = models.ForeignKey(
        Article,
        on_delete=models.CASCADE,
        related_name="events",
    )
    revision = models.ForeignKey(
        ArticleRevision,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="events",
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="article_events",
    )
    event_type = models.CharField(max_length=40, choices=EventType.choices)
    old_status = models.CharField(max_length=20, choices=ArticleStatus.choices, blank=True)
    new_status = models.CharField(max_length=20, choices=ArticleStatus.choices, blank=True)
    note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["created_at", "id"]

    def __str__(self) -> str:
        return f"{self.article.title}: {self.get_event_type_display()}"


class ArticleComment(ImmutableHistoryMixin):
    """Append-only comment left on an article by an editor or writer."""

    article = models.ForeignKey(
        Article,
        on_delete=models.CASCADE,
        related_name="comments",
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="article_comments",
    )
    body = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["created_at", "id"]

    def __str__(self) -> str:
        return f"Comment by {self.author.full_name} on {self.article.title}"


class OverdueAlertDismissal(models.Model):
    """Editor dismissal scoped to one scheduled time; a later schedule alerts again."""

    article = models.ForeignKey(Article, on_delete=models.CASCADE, related_name="alert_dismissals")
    scheduled_for = models.DateTimeField()
    dismissed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="overdue_alert_dismissals",
    )
    dismissed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["article", "scheduled_for"],
                name="unique_overdue_dismissal_per_schedule",
            )
        ]
