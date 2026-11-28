"""Small role-aware values shared by the navigation shell."""

from .services import overdue_articles_for


def navigation_alerts(request):
    user = getattr(request, "user", None)
    if user and user.is_authenticated and user.is_editor:
        alerts = overdue_articles_for(user)
        return {"overdue_alert_count": alerts.count()}
    return {"overdue_alert_count": 0}
