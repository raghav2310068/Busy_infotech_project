"""Views for sections, assignments, articles, revisions, and immutable timeline."""

from django.contrib import messages
import csv

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_POST

from accounts.models import User
from accounts.permissions import editor_required

from .forms import (
    ArticleCommentForm,
    ArticleCreateForm,
    ArticleEditForm,
    AssignArticleWriterForm,
    AssignWriterForm,
    RevisionForm,
    ScheduleForm,
    SectionForm,
)
from .models import Article, ArticleRevision, ArticleStatus, Section
from .services import (
    add_article_comment,
    approve_article,
    approve_revision,
    archive_section,
    article_timeline,
    assign_writer_to_article,
    assign_writer_to_section,
    create_article,
    create_section,
    dismiss_overdue_alert,
    edit_article,
    edit_revision,
    is_writer_assigned,
    my_articles_for,
    overdue_articles_for,
    open_revision,
    publish_article,
    publish_revision,
    remove_writer_from_section,
    remove_writer_from_article,
    require_can_create_article,
    require_can_edit_article,
    require_can_view_article,
    require_can_view_section,
    restore_section,
    schedule_article,
    schedule_revision,
    submit_article,
    submit_revision,
    unpublish_article,
    unpublish_revision,
    update_section,
    visible_articles_for,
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
    """Show a section, its assigned writers, and its articles."""
    section = get_object_or_404(
        Section.objects.select_related("owning_editor").prefetch_related("assignments__writer"),
        pk=pk,
    )
    require_can_view_section(request.user, section)
    assign_form = AssignWriterForm(section=section) if request.user.is_editor else None
    articles = section.articles.select_related("author").all()
    can_create_article = (not section.is_archived) and (
        request.user.is_editor or (request.user.is_writer and is_writer_assigned(request.user, section))
    )
    return render(
        request,
        "editorial/section_detail.html",
        {
            "section": section,
            "assignments": section.assignments.select_related("writer", "assigned_by").all(),
            "assign_form": assign_form,
            "articles": articles,
            "can_create_article": can_create_article,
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


# ---------------------------------------------------------------------------
# Articles, Lifecycle Transitions, Revisions, and Timeline Views
# ---------------------------------------------------------------------------


def _article_detail_context(
    request,
    article: Article,
    *,
    schedule_form: ScheduleForm | None = None,
    rev_schedule_form: ScheduleForm | None = None,
    comment_form: ArticleCommentForm | None = None,
    action_error: str | None = None,
) -> dict:
    user = request.user
    active_rev = article.active_revision
    writer_assignments = article.writer_assignments.select_related("writer", "assigned_by")
    writer_assignment_count = writer_assignments.count()
    assigned_writer_ids = set(writer_assignments.values_list("writer_id", flat=True))
    writer_can_edit = user.is_writer and (
        user.id == article.author_id or user.id in assigned_writer_ids
    )
    can_edit_article = (
        article.status != ArticleStatus.PUBLISHED
        and (user.is_editor or writer_can_edit)
    )
    can_submit_article = (
        article.status == ArticleStatus.DRAFT
        and (user.is_editor or writer_can_edit)
    )
    can_approve_article = (
        user.is_editor
        and article.status == ArticleStatus.IN_REVIEW
        and user.id != article.author_id
    )
    can_schedule_article = user.is_editor and article.status == ArticleStatus.APPROVED
    can_publish_article = user.is_editor and article.status in {
        ArticleStatus.APPROVED,
        ArticleStatus.SCHEDULED,
    }
    can_unpublish_article = user.is_editor and article.status in {
        ArticleStatus.SCHEDULED,
        ArticleStatus.PUBLISHED,
    }
    can_open_revision = (
        article.status == ArticleStatus.PUBLISHED
        and active_rev is None
        and (user.is_editor or writer_can_edit)
    )

    rev_permissions = {}
    if active_rev is not None:
        can_touch_rev = user.is_editor or (
            user.is_writer
            and (
                user.id == active_rev.created_by_id
                or user.id == article.author_id
                or user.id in assigned_writer_ids
            )
        )
        rev_permissions = {
            "can_edit": can_touch_rev,
            "can_submit": can_touch_rev and active_rev.status == ArticleStatus.DRAFT,
            "can_approve": (
                user.is_editor
                and active_rev.status == ArticleStatus.IN_REVIEW
                and user.id != active_rev.created_by_id
            ),
            "can_schedule": user.is_editor and active_rev.status == ArticleStatus.APPROVED,
            "can_publish": user.is_editor
            and active_rev.status in {ArticleStatus.APPROVED, ArticleStatus.SCHEDULED},
            "can_unpublish": user.is_editor and active_rev.status == ArticleStatus.SCHEDULED,
        }

    return {
        "article": article,
        "writer_assignments": writer_assignments,
        "assign_writer_form": (
            AssignArticleWriterForm(article=article)
            if user.is_editor and writer_assignment_count < 2
            else None
        ),
        "writer_assignment_count": writer_assignment_count,
        "active_revision": active_rev,
        "past_revisions": article.revisions.filter(status=ArticleStatus.PUBLISHED).select_related(
            "created_by", "approved_by"
        ),
        "timeline": article_timeline(article),
        "schedule_form": schedule_form or ScheduleForm(),
        "rev_schedule_form": rev_schedule_form or ScheduleForm(),
        "comment_form": comment_form or ArticleCommentForm(),
        "action_error": action_error,
        "can_edit_article": can_edit_article,
        "can_submit_article": can_submit_article,
        "can_approve_article": can_approve_article,
        "can_schedule_article": can_schedule_article,
        "can_publish_article": can_publish_article,
        "can_unpublish_article": can_unpublish_article,
        "can_open_revision": can_open_revision,
        "rev_permissions": rev_permissions,
    }


def _render_article_error(request, article: Article, error_message: str, **ctx_overrides):
    return render(
        request,
        "editorial/article_detail.html",
        _article_detail_context(request, article, action_error=error_message, **ctx_overrides),
        status=400,
    )


@login_required
@require_http_methods(["GET", "POST"])
def article_list_view(request):
    """Search, filter, sort, paginate, and perform editor bulk actions on visible articles."""
    articles = visible_articles_for(request.user)
    bulk_results = []
    if request.method == "POST":
        if not request.user.is_editor:
            raise PermissionDenied("Only editors can perform bulk article actions.")
        action = request.POST.get("bulk_action")
        article_ids = list(dict.fromkeys(request.POST.getlist("article_ids")))
        if action not in {"schedule", "unpublish"}:
            bulk_results.append({"id": "—", "ok": False, "message": "Choose a valid bulk action."})
        elif not article_ids:
            bulk_results.append({"id": "—", "ok": False, "message": "Select at least one article."})
        else:
            schedule_time = None
            schedule_error = None
            if action == "schedule":
                schedule_form = ScheduleForm(request.POST)
                if schedule_form.is_valid():
                    schedule_time = schedule_form.cleaned_data["scheduled_for"]
                else:
                    schedule_error = "; ".join(
                        f"{field}: {', '.join(errors)}" for field, errors in schedule_form.errors.items()
                    ) or "Enter a valid future publish time."
            valid_ids = []
            for value in article_ids:
                if not value.isdigit() or len(value) > 19:
                    continue
                try:
                    valid_ids.append(int(value))
                except ValueError:
                    continue
            scoped_articles = visible_articles_for(request.user).in_bulk(valid_ids)
            for article_id in article_ids:
                try:
                    parsed_id = int(article_id) if article_id.isdigit() and len(article_id) <= 19 else None
                except ValueError:
                    parsed_id = None
                article = scoped_articles.get(parsed_id) if parsed_id is not None else None
                if article is None:
                    bulk_results.append({"id": article_id, "ok": False, "message": "Article not found or not visible."})
                    continue
                if schedule_error:
                    bulk_results.append({"id": article_id, "title": article.title, "ok": False, "message": schedule_error})
                    continue
                try:
                    if action == "schedule":
                        schedule_article(actor=request.user, article=article, scheduled_for=schedule_time)
                    else:
                        unpublish_article(actor=request.user, article=article)
                except (ValidationError, PermissionDenied) as exc:
                    reason = "; ".join(exc.messages) if isinstance(exc, ValidationError) else str(exc)
                    bulk_results.append({"id": article_id, "title": article.title, "ok": False, "message": reason})
                else:
                    bulk_results.append({"id": article_id, "title": article.title, "ok": True, "message": "Action completed."})

    query = request.GET.get("q", "").strip()
    section_id = request.GET.get("section", "")
    status = request.GET.get("status", "")
    author_id = request.GET.get("author", "")
    sort = request.GET.get("sort", "updated")
    if query:
        articles = articles.filter(Q(title__icontains=query) | Q(body__icontains=query))
    sections = visible_sections_for(request.user)
    if section_id.isdigit() and sections.filter(pk=section_id).exists():
        articles = articles.filter(section_id=section_id)
    if status in ArticleStatus.values:
        articles = articles.filter(status=status)
    if author_id.isdigit():
        articles = articles.filter(author_id=author_id)
    sort_fields = {
        "updated": ("-updated_at", "-id"),
        "status": ("status", "-updated_at", "-id"),
        "publish_time": ("publish_sort", "-updated_at", "-id"),
    }
    if sort == "publish_time":
        from django.db.models.functions import Coalesce
        articles = articles.annotate(publish_sort=Coalesce("scheduled_for", "published_at"))
    articles = articles.order_by(*sort_fields.get(sort, sort_fields["updated"]))
    paginator = Paginator(articles, 20)
    page_obj = paginator.get_page(request.GET.get("page"))
    authors = User.objects.filter(articles__in=visible_articles_for(request.user)).distinct().order_by("full_name")
    can_create = (
        request.user.is_editor
        or (
            request.user.is_writer
            and visible_sections_for(request.user, include_archived=False).exists()
        )
    )
    return render(
        request,
        "editorial/article_list.html",
        {
            "articles": page_obj.object_list,
            "page_obj": page_obj,
            "total_matches": paginator.count,
            "filter_sections": sections,
            "filter_authors": authors,
            "status_choices": ArticleStatus.choices,
            "filters": {"q": query, "section": section_id, "status": status, "author": author_id, "sort": sort},
            "bulk_results": bulk_results,
            "page_title": "Articles",
            "page_subtitle": (
                "All articles across active newsroom sections."
                if request.user.is_editor
                else "Articles in sections you are assigned to."
            ),
            "can_create": can_create,
            "is_my_articles": False,
        },
    )


@login_required
def editorial_calendar_csv_view(request):
    """Export scheduled and published articles visible to the current user."""
    rows = visible_articles_for(request.user).filter(
        status__in=[ArticleStatus.SCHEDULED, ArticleStatus.PUBLISHED]
    ).order_by("section__name", "scheduled_for", "published_at", "title")
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="editorial-calendar.csv"'
    writer = csv.writer(response)
    writer.writerow(["Article", "Section", "Author", "Status", "Publish time"])
    for article in rows:
        writer.writerow([
            article.title,
            article.section.name,
            article.author.full_name,
            article.get_status_display(),
            article.publish_time.isoformat() if article.publish_time else "",
        ])
    return response


@login_required
def overdue_alerts_view(request):
    if not request.user.is_editor:
        raise PermissionDenied("Only editors can view overdue publish alerts.")
    return render(request, "editorial/overdue_alerts.html", {"overdue_articles": overdue_articles_for(request.user)})


@login_required
@require_POST
def overdue_alert_dismiss_view(request, pk: int):
    if not request.user.is_editor:
        raise PermissionDenied("Only editors can dismiss overdue publish alerts.")
    article = get_object_or_404(Article, pk=pk)
    try:
        dismiss_overdue_alert(actor=request.user, article=article)
    except ValidationError as exc:
        messages.error(request, "; ".join(exc.messages))
    else:
        messages.success(request, f'Overdue alert dismissed for "{article.title}".')
    return redirect("editorial:overdue_alerts")


@login_required
def my_articles_view(request):
    """List every article authored by the signed-in user."""
    articles = my_articles_for(request.user)
    can_create = (
        request.user.is_editor
        or (
            request.user.is_writer
            and visible_sections_for(request.user, include_archived=False).exists()
        )
    )
    return render(
        request,
        "editorial/article_list.html",
        {
            "articles": articles,
            "page_title": "My Articles",
            "page_subtitle": "Every article you have written across the newsroom.",
            "can_create": can_create,
            "is_my_articles": True,
        },
    )


@login_required
@require_http_methods(["GET", "POST"])
def article_create_view(request):
    """Draft a new article in an allowed active section."""
    allowed_sections = visible_sections_for(request.user, include_archived=False)
    preselected_section = None
    section_param = request.GET.get("section")
    if section_param:
        preselected_section = get_object_or_404(Section, pk=section_param)
        require_can_create_article(request.user, preselected_section)

    if not request.user.is_editor and not allowed_sections.exists():
        raise PermissionDenied("You must be assigned to at least one active section to create articles.")

    initial = {"section": preselected_section} if preselected_section else None
    form = ArticleCreateForm(
        request.POST or None,
        allowed_sections=allowed_sections,
        initial=initial,
    )
    if request.method == "POST" and form.is_valid():
        try:
            article = create_article(
                actor=request.user,
                section=form.cleaned_data["section"],
                title=form.cleaned_data["title"],
                body=form.cleaned_data["body"],
            )
        except ValidationError as exc:
            form.add_error(None, exc.message)
        else:
            messages.success(request, f'Draft "{article.title}" created.')
            return redirect("editorial:article_detail", pk=article.pk)

    return render(
        request,
        "editorial/article_form.html",
        {
            "form": form,
            "heading": "Draft a new article",
            "submit_label": "Save draft",
            "cancel_url": (
                redirect("editorial:section_detail", pk=preselected_section.pk).url
                if preselected_section
                else redirect("editorial:article_list").url
            ),
        },
    )


@login_required
def article_detail_view(request, pk: int):
    """Display an article, its lifecycle controls, active revision, and immutable timeline."""
    article = get_object_or_404(
        Article.objects.select_related("section", "author", "approved_by"),
        pk=pk,
    )
    require_can_view_article(request.user, article)
    return render(
        request,
        "editorial/article_detail.html",
        _article_detail_context(request, article),
    )


@login_required
@require_POST
def article_assign_writer_view(request, pk: int):
    """Let editors assign up to two section writers as additional article collaborators."""
    if not request.user.is_editor:
        raise PermissionDenied("Only editors can assign writers to an article.")
    article = get_object_or_404(Article.objects.select_related("section", "author"), pk=pk)
    form = AssignArticleWriterForm(request.POST, article=article)
    if not form.is_valid():
        messages.error(request, "; ".join(form.errors.get("writer", form.non_field_errors())))
        return redirect("editorial:article_detail", pk=article.pk)
    try:
        assign_writer_to_article(
            actor=request.user,
            article=article,
            writer=form.cleaned_data["writer"],
        )
    except ValidationError as exc:
        messages.error(request, "; ".join(exc.messages))
    else:
        messages.success(request, f'{form.cleaned_data["writer"].full_name} assigned to "{article.title}".')
    return redirect("editorial:article_detail", pk=article.pk)


@login_required
@require_POST
def article_remove_writer_view(request, pk: int, writer_id: int):
    """Let editors remove an additional article writer without changing its author."""
    if not request.user.is_editor:
        raise PermissionDenied("Only editors can remove writers from an article.")
    article = get_object_or_404(Article, pk=pk)
    writer = get_object_or_404(User, pk=writer_id, role=User.Role.WRITER)
    try:
        remove_writer_from_article(actor=request.user, article=article, writer=writer)
    except ValidationError as exc:
        messages.error(request, "; ".join(exc.messages))
    else:
        messages.success(request, f'{writer.full_name} removed from "{article.title}".')
    return redirect("editorial:article_detail", pk=article.pk)


@login_required
@require_http_methods(["GET", "POST"])
def article_edit_view(request, pk: int):
    """Edit an unpublished article; rejects direct edits to Published articles."""
    article = get_object_or_404(Article.objects.select_related("section", "author"), pk=pk)
    require_can_edit_article(request.user, article)
    if article.status == ArticleStatus.PUBLISHED:
        return _render_article_error(
            request,
            article,
            "Published articles cannot be edited directly. Open a new revision instead.",
        )

    form = ArticleEditForm(request.POST or None, instance=article)
    if request.method == "POST" and form.is_valid():
        previous_status = article.status
        # ModelForm validation copies submitted values onto its instance. Restore the
        # persisted baseline before the service compares old and new content.
        article.refresh_from_db()
        try:
            updated = edit_article(
                actor=request.user,
                article=article,
                title=form.cleaned_data["title"],
                body=form.cleaned_data["body"],
            )
        except ValidationError as exc:
            form.add_error(None, exc.message)
        else:
            if previous_status in {ArticleStatus.APPROVED, ArticleStatus.SCHEDULED} and updated.status == ArticleStatus.IN_REVIEW:
                messages.info(
                    request,
                    "Article updated and returned to In Review because its content changed.",
                )
            else:
                messages.success(request, "Article changes saved.")
            return redirect("editorial:article_detail", pk=article.pk)

    return render(
        request,
        "editorial/article_form.html",
        {
            "form": form,
            "article": article,
            "heading": f"Edit: {article.title}",
            "submit_label": "Save changes",
            "cancel_url": redirect("editorial:article_detail", pk=article.pk).url,
            "revert_notice": article.status in {ArticleStatus.APPROVED, ArticleStatus.SCHEDULED},
        },
    )


@login_required
@require_POST
def article_submit_view(request, pk: int):
    """Submit a Draft article for review."""
    article = get_object_or_404(Article.objects.select_related("section", "author"), pk=pk)
    try:
        submit_article(actor=request.user, article=article)
    except ValidationError as exc:
        return _render_article_error(request, article, exc.message)
    messages.success(request, f'"{article.title}" submitted for editorial review.')
    return redirect("editorial:article_detail", pk=article.pk)


@editor_required
@require_POST
def article_approve_view(request, pk: int):
    """Approve an In Review article (non-author editors only)."""
    article = get_object_or_404(Article.objects.select_related("section", "author"), pk=pk)
    try:
        approve_article(actor=request.user, article=article)
    except ValidationError as exc:
        return _render_article_error(request, article, exc.message)
    messages.success(request, f'"{article.title}" approved.')
    return redirect("editorial:article_detail", pk=article.pk)


@editor_required
@require_POST
def article_schedule_view(request, pk: int):
    """Schedule an Approved article for a future publish time."""
    article = get_object_or_404(Article.objects.select_related("section", "author"), pk=pk)
    form = ScheduleForm(request.POST)
    if not form.is_valid():
        return _render_article_error(
            request,
            article,
            "Please enter a valid future publish date and time.",
            schedule_form=form,
        )
    try:
        schedule_article(
            actor=request.user,
            article=article,
            scheduled_for=form.cleaned_data["scheduled_for"],
        )
    except ValidationError as exc:
        return _render_article_error(request, article, exc.message, schedule_form=form)
    messages.success(request, f'"{article.title}" scheduled.')
    return redirect("editorial:article_detail", pk=article.pk)


@editor_required
@require_POST
def article_publish_view(request, pk: int):
    """Publish an Approved or Scheduled article immediately."""
    article = get_object_or_404(Article.objects.select_related("section", "author"), pk=pk)
    try:
        publish_article(actor=request.user, article=article)
    except ValidationError as exc:
        return _render_article_error(request, article, exc.message)
    messages.success(request, f'"{article.title}" is now Published.')
    return redirect("editorial:article_detail", pk=article.pk)


@editor_required
@require_POST
def article_unpublish_view(request, pk: int):
    """Unpublish a Scheduled or Published article back to Approved."""
    article = get_object_or_404(Article.objects.select_related("section", "author"), pk=pk)
    try:
        unpublish_article(actor=request.user, article=article)
    except ValidationError as exc:
        return _render_article_error(request, article, exc.message)
    messages.success(request, f'"{article.title}" returned to Approved.')
    return redirect("editorial:article_detail", pk=article.pk)


@login_required
@require_POST
def article_comment_view(request, pk: int):
    """Append an immutable comment to an article's timeline."""
    article = get_object_or_404(Article.objects.select_related("section", "author"), pk=pk)
    form = ArticleCommentForm(request.POST)
    if not form.is_valid():
        return _render_article_error(
            request,
            article,
            "Comment body cannot be empty.",
            comment_form=form,
        )
    try:
        add_article_comment(
            actor=request.user,
            article=article,
            body=form.cleaned_data["body"],
        )
    except ValidationError as exc:
        return _render_article_error(request, article, exc.message, comment_form=form)
    messages.success(request, "Comment added to timeline.")
    return redirect("editorial:article_detail", pk=article.pk)


@login_required
@require_http_methods(["GET", "POST"])
def revision_open_view(request, pk: int):
    """Open a new Draft revision on a Published article."""
    article = get_object_or_404(Article.objects.select_related("section", "author"), pk=pk)
    require_can_edit_article(request.user, article)
    if article.status != ArticleStatus.PUBLISHED:
        return _render_article_error(
            request,
            article,
            "Revisions can only be opened on Published articles.",
        )
    if article.active_revision is not None:
        return _render_article_error(
            request,
            article,
            "An open revision already exists for this article.",
        )

    form = RevisionForm(
        request.POST or None,
        initial={"title": article.title, "body": article.body},
    )
    if request.method == "POST" and form.is_valid():
        try:
            rev = open_revision(
                actor=request.user,
                article=article,
                title=form.cleaned_data["title"],
                body=form.cleaned_data["body"],
            )
        except ValidationError as exc:
            form.add_error(None, exc.message)
        else:
            messages.success(request, f"Revision #{rev.revision_number} opened in Draft.")
            return redirect("editorial:article_detail", pk=article.pk)

    return render(
        request,
        "editorial/article_form.html",
        {
            "form": form,
            "article": article,
            "heading": f"Open new revision for: {article.title}",
            "submit_label": "Open revision (Draft)",
            "cancel_url": redirect("editorial:article_detail", pk=article.pk).url,
        },
    )


@login_required
@require_http_methods(["GET", "POST"])
def revision_edit_view(request, pk: int, rev_pk: int):
    """Edit an open revision."""
    article = get_object_or_404(Article.objects.select_related("section", "author"), pk=pk)
    revision = get_object_or_404(ArticleRevision, pk=rev_pk, article=article)
    if revision.status == ArticleStatus.PUBLISHED:
        return _render_article_error(request, article, "Published revisions cannot be edited.")

    form = RevisionForm(request.POST or None, instance=revision)
    if request.method == "POST" and form.is_valid():
        previous_status = revision.status
        revision.refresh_from_db()
        try:
            updated = edit_revision(
                actor=request.user,
                revision=revision,
                title=form.cleaned_data["title"],
                body=form.cleaned_data["body"],
            )
        except ValidationError as exc:
            form.add_error(None, exc.message)
        else:
            if previous_status in {ArticleStatus.APPROVED, ArticleStatus.SCHEDULED} and updated.status == ArticleStatus.IN_REVIEW:
                messages.info(
                    request,
                    f"Revision #{revision.revision_number} updated and returned to In Review.",
                )
            else:
                messages.success(request, f"Revision #{revision.revision_number} updated.")
            return redirect("editorial:article_detail", pk=article.pk)

    return render(
        request,
        "editorial/article_form.html",
        {
            "form": form,
            "article": article,
            "heading": f"Edit Revision #{revision.revision_number}: {article.title}",
            "submit_label": "Save revision",
            "cancel_url": redirect("editorial:article_detail", pk=article.pk).url,
            "revert_notice": revision.status in {ArticleStatus.APPROVED, ArticleStatus.SCHEDULED},
        },
    )


@login_required
@require_POST
def revision_submit_view(request, pk: int, rev_pk: int):
    """Submit a Draft revision for editorial review."""
    article = get_object_or_404(Article.objects.select_related("section", "author"), pk=pk)
    revision = get_object_or_404(ArticleRevision, pk=rev_pk, article=article)
    try:
        submit_revision(actor=request.user, revision=revision)
    except ValidationError as exc:
        return _render_article_error(request, article, exc.message)
    messages.success(request, f"Revision #{revision.revision_number} submitted for review.")
    return redirect("editorial:article_detail", pk=article.pk)


@editor_required
@require_POST
def revision_approve_view(request, pk: int, rev_pk: int):
    """Approve an In Review revision (editors other than revision creator)."""
    article = get_object_or_404(Article.objects.select_related("section", "author"), pk=pk)
    revision = get_object_or_404(ArticleRevision, pk=rev_pk, article=article)
    try:
        approve_revision(actor=request.user, revision=revision)
    except ValidationError as exc:
        return _render_article_error(request, article, exc.message)
    messages.success(request, f"Revision #{revision.revision_number} approved.")
    return redirect("editorial:article_detail", pk=article.pk)


@editor_required
@require_POST
def revision_schedule_view(request, pk: int, rev_pk: int):
    """Schedule an Approved revision for a future publish time."""
    article = get_object_or_404(Article.objects.select_related("section", "author"), pk=pk)
    revision = get_object_or_404(ArticleRevision, pk=rev_pk, article=article)
    form = ScheduleForm(request.POST)
    if not form.is_valid():
        return _render_article_error(
            request,
            article,
            "Please enter a valid future publish date and time for the revision.",
            rev_schedule_form=form,
        )
    try:
        schedule_revision(
            actor=request.user,
            revision=revision,
            scheduled_for=form.cleaned_data["scheduled_for"],
        )
    except ValidationError as exc:
        return _render_article_error(request, article, exc.message, rev_schedule_form=form)
    messages.success(request, f"Revision #{revision.revision_number} scheduled.")
    return redirect("editorial:article_detail", pk=article.pk)


@editor_required
@require_POST
def revision_publish_view(request, pk: int, rev_pk: int):
    """Publish an Approved or Scheduled revision, replacing the live article content."""
    article = get_object_or_404(Article.objects.select_related("section", "author"), pk=pk)
    revision = get_object_or_404(ArticleRevision, pk=rev_pk, article=article)
    try:
        publish_revision(actor=request.user, revision=revision)
    except ValidationError as exc:
        return _render_article_error(request, article, exc.message)
    messages.success(
        request,
        f"Revision #{revision.revision_number} published and live article updated.",
    )
    return redirect("editorial:article_detail", pk=article.pk)


@editor_required
@require_POST
def revision_unpublish_view(request, pk: int, rev_pk: int):
    """Unschedule a Scheduled revision back to Approved."""
    article = get_object_or_404(Article.objects.select_related("section", "author"), pk=pk)
    revision = get_object_or_404(ArticleRevision, pk=rev_pk, article=article)
    try:
        unpublish_revision(actor=request.user, revision=revision)
    except ValidationError as exc:
        return _render_article_error(request, article, exc.message)
    messages.success(request, f"Revision #{revision.revision_number} returned to Approved.")
    return redirect("editorial:article_detail", pk=article.pk)
