from celery import shared_task
from django.conf import settings
from django.utils import timezone


@shared_task
def purge_unverified_accounts():
    from cutora.accounts.models import User

    cutoff = timezone.now() - timezone.timedelta(days=settings.UNVERIFIED_ACCOUNT_PURGE_DAYS)
    deleted, _ = User.objects.filter(
        email_verified_at__isnull=True,
        date_joined__lt=cutoff,
    ).delete()
    return f"Purged {deleted} unverified accounts"


@shared_task
def purge_expired_data():
    from cutora.ai.models import AISession
    from cutora.notifications.models import Notification
    from cutora.audit.models import AuditLog

    now = timezone.now()

    measurement_cutoff = now - timezone.timedelta(days=settings.MEASUREMENT_RETENTION_DAYS)
    AISession.objects.filter(
        created_at__lt=measurement_cutoff,
    ).delete()

    notification_cutoff = now - timezone.timedelta(days=settings.NOTIFICATION_RETENTION_DAYS)
    Notification.objects.filter(created_at__lt=notification_cutoff).delete()

    audit_cutoff = now - timezone.timedelta(days=settings.AUDIT_LOG_RETENTION_DAYS)
    AuditLog.objects.filter(at__lt=audit_cutoff).delete()


@shared_task
def cleanup_expired_images():
    from cutora.ai.models import AICaptureImage

    now = timezone.now()
    expired_images = AICaptureImage.objects.filter(
        deleted_at__isnull=True,
        session__keep_images_until__lt=now,
    ).select_related("session")

    from django.core.files.storage import storages

    private_storage = storages["private"]
    count = 0
    for image in expired_images:
        if image.storage_key:
            try:
                private_storage.delete(image.storage_key)
            except Exception:
                pass
        image.deleted_at = now
        image.save(update_fields=["deleted_at"])
        count += 1
    return f"Cleaned up {count} expired images"
