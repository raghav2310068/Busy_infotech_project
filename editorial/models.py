"""Editorial domain models: Sections and writer assignments."""

from django.conf import settings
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
