"""Small role-aware values shared by the navigation shell."""

from accounts.models import Notification

from .services import overdue_articles_for


def navigation_alerts(request):
    user = getattr(request, "user", None)
    if user and user.is_authenticated:
        unread_notifications = Notification.objects.filter(recipient=user, read_at__isnull=True).count()
    else:
        unread_notifications = 0
    if user and user.is_authenticated and user.is_editor:
        alerts = overdue_articles_for(user)
        return {"overdue_alert_count": alerts.count(), "unread_notification_count": unread_notifications}
    return {"overdue_alert_count": 0, "unread_notification_count": unread_notifications}
