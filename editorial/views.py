"""Views for sections and writer assignments (Goals 2 & 5)."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_POST

from accounts.models import User
from accounts.permissions import editor_required

from .forms import AssignWriterForm, SectionForm
from .models import Section
from .services import (
    archive_section,
    assign_writer_to_section,
    create_section,
    remove_writer_from_section,
    require_can_view_section,
    restore_section,
    update_section,
    visible_sections_for,
)


@login_required
def section_list_view(request):
    """List sections visible to the user (hiding archived by default)."""
    show_archived = request.user.is_editor and request.GET.get("show_archived") == "1"
    sections = visible_sections_for(request.user, include_archived=show_archived)
    archived_count = Section.objects.filter(is_archived=True).count() if request.user.is_editor else 0
    return render(
        request,
        "editorial/section_list.html",
        {
            "sections": sections,
            "show_archived": show_archived,
            "archived_count": archived_count,
        },
    )


@editor_required
@require_http_methods(["GET", "POST"])
def section_create_view(request):
    """Create a new section (editors only)."""
    form = SectionForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            section = create_section(
                actor=request.user,
                name=form.cleaned_data["name"],
                description=form.cleaned_data["description"],
                owning_editor=form.cleaned_data["owning_editor"],
            )
        except ValidationError as exc:
            form.add_error(None, exc.message)
        else:
            messages.success(request, f'Section "{section.name}" created.')
            return redirect("editorial:section_detail", pk=section.pk)

    return render(
        request,
        "editorial/section_form.html",
        {"form": form, "is_edit": False},
    )


@login_required
def section_detail_view(request, pk: int):
    """Show a section, its assigned writers, and (next goal) its articles."""
    section = get_object_or_404(
        Section.objects.select_related("owning_editor").prefetch_related("assignments__writer"),
        pk=pk,
    )
    require_can_view_section(request.user, section)
    assign_form = AssignWriterForm(section=section) if request.user.is_editor else None
    return render(
        request,
        "editorial/section_detail.html",
        {
            "section": section,
            "assignments": section.assignments.select_related("writer", "assigned_by").all(),
            "assign_form": assign_form,
        },
    )


@editor_required
@require_http_methods(["GET", "POST"])
def section_edit_view(request, pk: int):
    """Edit an existing section (editors only)."""
    section = get_object_or_404(Section, pk=pk)
    form = SectionForm(request.POST or None, instance=section)
    if request.method == "POST" and form.is_valid():
        try:
            update_section(
                actor=request.user,
                section=section,
                name=form.cleaned_data["name"],
                description=form.cleaned_data["description"],
                owning_editor=form.cleaned_data["owning_editor"],
            )
        except ValidationError as exc:
            form.add_error(None, exc.message)
        else:
            messages.success(request, f'Section "{section.name}" updated.')
            return redirect("editorial:section_detail", pk=section.pk)

    return render(
        request,
        "editorial/section_form.html",
        {"form": form, "section": section, "is_edit": True},
    )


@editor_required
@require_POST
def section_archive_view(request, pk: int):
    """Archive a section without deleting its articles (editors only)."""
    section = get_object_or_404(Section, pk=pk)
    try:
        archive_section(actor=request.user, section=section)
    except ValidationError as exc:
        messages.error(request, exc.message)
    else:
        messages.success(request, f'Section "{section.name}" archived.')
    return redirect("editorial:section_list")


@editor_required
@require_POST
def section_restore_view(request, pk: int):
    """Restore an archived section (editors only)."""
    section = get_object_or_404(Section, pk=pk)
    try:
        restore_section(actor=request.user, section=section)
    except ValidationError as exc:
        messages.error(request, exc.message)
    else:
        messages.success(request, f'Section "{section.name}" restored.')
    return redirect("editorial:section_detail", pk=section.pk)


@editor_required
@require_POST
def assign_writer_view(request, pk: int):
    """Assign a writer to a section (editors only)."""
    section = get_object_or_404(Section, pk=pk)
    form = AssignWriterForm(request.POST, section=section)
    if form.is_valid():
        writer = form.cleaned_data["writer"]
        try:
            assign_writer_to_section(actor=request.user, section=section, writer=writer)
        except ValidationError as exc:
            messages.error(request, exc.message)
        else:
            messages.success(request, f"{writer.full_name} assigned to {section.name}.")
    else:
        messages.error(request, "Please select a valid unassigned writer.")
    return redirect("editorial:section_detail", pk=section.pk)


@editor_required
@require_POST
def remove_writer_view(request, pk: int, writer_id: int):
    """Remove a writer assignment from a section (editors only)."""
    section = get_object_or_404(Section, pk=pk)
    writer = get_object_or_404(User, pk=writer_id)
    try:
        remove_writer_from_section(actor=request.user, section=section, writer=writer)
    except ValidationError as exc:
        messages.error(request, exc.message)
    else:
        messages.success(request, f"{writer.full_name} removed from {section.name}.")
    return redirect("editorial:section_detail", pk=section.pk)
