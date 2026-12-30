import uuid

from django.db import models


class PlatformSetting(models.Model):
    """A single platform-wide key/value, editable only by a super admin.

    Used for branding that belongs to CUTORA itself rather than to any one
    shop — currently the landing-page hero image. A key/value row avoids a
    migration every time another piece of platform branding is added.

    The CUTORA logo is deliberately NOT stored here: it is part of the
    product's identity and ships as code, so it cannot be replaced at runtime.
    """

    LANDING_HERO = "landing_hero_image"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    key = models.CharField(max_length=64, unique=True)
    value = models.TextField(blank=True, default="")
    image = models.ImageField(upload_to="platform/", null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )

    class Meta:
        db_table = "platform_setting"

    def __str__(self):
        return self.key
