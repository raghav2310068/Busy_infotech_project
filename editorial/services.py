"""Transactional domain services and RBAC enforcement for sections and assignments."""

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import QuerySet
from django.utils import timezone

from accounts.models import User
from accounts.permissions import require_authenticated, require_editor

from .models import Section, SectionAssignment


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
