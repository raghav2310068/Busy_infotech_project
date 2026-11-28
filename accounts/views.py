"""Authentication, role-aware home shell, and editor-only team directory views."""

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_POST

from editorial.services import dashboard_metrics_for, visible_sections_for

from .forms import EmailLoginForm, WriterSignupForm
from .models import EditorPromotionRequest, Notification, User
from .permissions import editor_required
from .services import approve_editor_promotion, request_editor_promotion


class NewsroomLoginView(LoginView):
    """Sign in using email and password."""

    template_name = "accounts/login.html"
    authentication_form = EmailLoginForm
    redirect_authenticated_user = True


class NewsroomLogoutView(LogoutView):
    """Sign out via POST."""

    next_page = "accounts:login"


@require_http_methods(["GET", "POST"])
def signup_view(request):
    """Allow new writers to register; editors must be provisioned by an admin/seed."""
    if request.user.is_authenticated:
        return redirect("home")

    form = WriterSignupForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, f"Welcome to the newsroom, {user.full_name}.")
        return redirect("home")

    return render(request, "accounts/signup.html", {"form": form})


@login_required
def home_view(request):
    """Landing dashboard summarizing role capabilities, metrics, breakdowns, and recent work."""
    context: dict = {}
    if not request.user.is_admin:
        context["dashboard"] = dashboard_metrics_for(request.user)
        context["can_create_article"] = request.user.is_editor or (
            request.user.is_writer
            and visible_sections_for(request.user, include_archived=False).exists()
        )
    return render(request, "home.html", context)


@editor_required
def team_list_view(request):
    """Editor-only directory of newsroom editors and writers."""
    users = User.objects.all()
    promotions = EditorPromotionRequest.objects.filter(status=EditorPromotionRequest.Status.PENDING).select_related(
        "writer", "requested_by"
    ).prefetch_related("approvals__editor")
    return render(request, "accounts/team.html", {"users": users, "promotions": promotions})


@editor_required
@require_POST
def request_editor_promotion_view(request, user_id: int):
    writer = get_object_or_404(User, pk=user_id)
    try:
        request_editor_promotion(actor=request.user, writer=writer)
    except ValidationError as exc:
        messages.error(request, "; ".join(exc.messages))
    else:
        messages.success(request, f"Promotion request for {writer.full_name} is awaiting a second editor's approval.")
    return redirect("accounts:team")


@editor_required
@require_POST
def approve_editor_promotion_view(request, promotion_id: int):
    promotion = get_object_or_404(EditorPromotionRequest, pk=promotion_id)
    try:
        promoted = approve_editor_promotion(actor=request.user, promotion=promotion)
    except ValidationError as exc:
        messages.error(request, "; ".join(exc.messages))
    else:
        messages.success(
            request,
            f"{promotion.writer.full_name} is now an editor." if promoted else "Your approval was recorded; a second editor approval is still needed.",
        )
    return redirect("accounts:team")


@login_required
def notification_list_view(request):
    return render(
        request,
        "accounts/notifications.html",
        {"notifications": Notification.objects.filter(recipient=request.user)[:100]},
    )


@login_required
@require_POST
def notification_read_view(request, notification_id: int):
    notification = get_object_or_404(Notification, pk=notification_id, recipient=request.user)
    if notification.read_at is None:
        notification.read_at = timezone.now()
        notification.save(update_fields=["read_at"])
    return redirect(notification.url or "accounts:notifications")
