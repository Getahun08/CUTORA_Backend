import uuid

from django.conf import settings
from django.db import models

from cutora.accounts.models import ConsentRecord
from cutora.catalog.models import Hairstyle
from cutora.core.models import TimestampedModel
from cutora.shops.models import Shop


class AISession(TimestampedModel):
    class Status(models.TextChoices):
        QUEUED = "QUEUED", "Queued"
        PROCESSING = "PROCESSING", "Processing"
        SUCCEEDED = "SUCCEEDED", "Succeeded"
        FAILED = "FAILED", "Failed"

    class FaceShape(models.TextChoices):
        OVAL = "OVAL", "Oval"
        ROUND = "ROUND", "Round"
        SQUARE = "SQUARE", "Square"
        OBLONG = "OBLONG", "Oblong"
        HEART = "HEART", "Heart"
        DIAMOND = "DIAMOND", "Diamond"

    class Confidence(models.TextChoices):
        CLEAR = "CLEAR", "Clear"
        LIKELY = "LIKELY", "Likely"
        UNCERTAIN = "UNCERTAIN", "Uncertain"

    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="ai_sessions"
    )
    shop = models.ForeignKey(Shop, on_delete=models.CASCADE, related_name="ai_sessions")
    consent = models.ForeignKey(
        ConsentRecord, on_delete=models.CASCADE, related_name="ai_sessions"
    )
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.QUEUED
    )
    provider = models.CharField(max_length=50, blank=True, default="")
    provider_version = models.CharField(max_length=20, blank=True, default="")
    measurements = models.JSONField(default=dict, blank=True)
    face_shape = models.CharField(
        max_length=20, choices=FaceShape.choices, blank=True, default=""
    )
    shape_confidence = models.CharField(
        max_length=20, choices=Confidence.choices, blank=True, default=""
    )
    questionnaire = models.JSONField(default=dict, blank=True)
    keep_images_until = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "ai_session"
        indexes = [
            models.Index(fields=["customer", "created_at"]),
        ]

    def __str__(self):
        return f"AI Session {self.id} - {self.status}"


class AICaptureImage(models.Model):
    class View(models.TextChoices):
        FRONT = "FRONT", "Front"
        LEFT = "LEFT", "Left"
        RIGHT = "RIGHT", "Right"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session = models.ForeignKey(AISession, on_delete=models.CASCADE, related_name="images")
    view = models.CharField(max_length=10, choices=View.choices)
    storage_key = models.CharField(max_length=500)
    sha256 = models.CharField(max_length=64)
    size_bytes = models.PositiveIntegerField()
    deleted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "ai_capture_image"
        unique_together = [("session", "view")]

    def __str__(self):
        return f"{self.session_id} - {self.view}"


class AIRecommendation(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session = models.ForeignKey(AISession, on_delete=models.CASCADE, related_name="recommendations")
    hairstyle = models.ForeignKey(Hairstyle, on_delete=models.CASCADE, related_name="recommendations")
    rank = models.PositiveIntegerField()
    score = models.DecimalField(max_digits=5, decimal_places=2)
    reasons = models.JSONField(default=list)
    considerations = models.JSONField(default=list)

    class Meta:
        db_table = "ai_recommendation"
        unique_together = [("session", "rank")]
        ordering = ["rank"]

    def __str__(self):
        return f"Rec #{self.rank} for session {self.session_id}"
