from .models import Notification


def create_notification(user, notification_type, payload=None, shop=None):
    return Notification.objects.create(
        user=user,
        shop=shop,
        type=notification_type,
        payload=payload or {},
    )
