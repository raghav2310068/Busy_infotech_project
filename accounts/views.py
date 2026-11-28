"""Authentication, role-aware home shell, and editor-only team directory views."""

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods

from editorial.services import dashboard_metrics_for, visible_sections_for

from .forms import EmailLoginForm, WriterSignupForm
from .models import User
from .permissions import editor_required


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
    return render(request, "accounts/team.html", {"users": users})
