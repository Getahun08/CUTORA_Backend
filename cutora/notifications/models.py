import uuid

from django.conf import settings
from django.db import models

from cutora.shops.models import Shop


class Notification(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications"
    )
    shop = models.ForeignKey(
        Shop, on_delete=models.CASCADE, related_name="notifications", null=True, blank=True
    )
    type = models.CharField(max_length=50)
    payload = models.JSONField(default=dict)
    read_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "notifications_notification"
        indexes = [
            models.Index(fields=["user", "read_at", "created_at"]),
        ]
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.type} for {self.user.email}"
