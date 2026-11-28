"""Server-side role and authorization guards."""

from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied

from .models import User


def require_authenticated(user: User) -> None:
    """Raise PermissionDenied if the user is not signed in."""
    if not user or not user.is_authenticated:
        raise PermissionDenied("Authentication is required.")


def require_editor(user: User, message: str = "Only editors can perform this action.") -> None:
    """Raise PermissionDenied unless the authenticated user holds the editor role."""
    require_authenticated(user)
    if not user.is_editor:
        raise PermissionDenied(message)


def editor_required(view_func):
    """View decorator enforcing login and editor role on the server."""

    @login_required
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        require_editor(request.user)
        return view_func(request, *args, **kwargs)

    return _wrapped
