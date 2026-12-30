import secrets
import uuid

from django.db import models

from cutora.core.models import TimestampedModel
from cutora.shops.models import Shop


def generate_code():
    return secrets.token_urlsafe(8)[:10]


class QRCode(TimestampedModel):
    shop = models.ForeignKey(Shop, on_delete=models.CASCADE, related_name="qr_codes")
    code = models.CharField(max_length=20, unique=True, default=generate_code)
    label = models.CharField(max_length=100, blank=True, default="")
    is_active = models.BooleanField(default=True)
    revoked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "qr_code"

    def __str__(self):
        return f"QR {self.code} for {self.shop.name}"


class QRScanDaily(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    qr = models.ForeignKey(QRCode, on_delete=models.CASCADE, related_name="daily_scans")
    date = models.DateField()
    count = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "qr_scan_daily"
        unique_together = [("qr", "date")]

    def __str__(self):
        return f"{self.qr.code} on {self.date}: {self.count}"
