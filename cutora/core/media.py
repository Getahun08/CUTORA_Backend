"""One place that turns a stored object key into a URL a browser can fetch.

Image URLs were being built in three different ways — f-string concatenation
with PUBLIC_MEDIA_BASE_URL in the catalog, storage.url() in shops, and nothing
at all for shop logos. With PUBLIC_MEDIA_BASE_URL unset in development the
catalog produced root-relative paths like "/demo/styles/fade.jpg", which the
browser resolved against the frontend origin and 404'd.
"""

from django.conf import settings
from django.core.files.storage import storages


def media_url(storage_key: str | None) -> str:
    """Absolute (or site-root) URL for a stored object. "" when there is none.

    Prefers PUBLIC_MEDIA_BASE_URL (the R2 public bucket in production) and
    falls back to the default storage backend, which in development is the
    local filesystem served from MEDIA_URL.
    """
    if not storage_key:
        return ""

    base = (getattr(settings, "PUBLIC_MEDIA_BASE_URL", "") or "").rstrip("/")
    if base:
        return f"{base}/{storage_key.lstrip('/')}"

    try:
        return storages["default"].url(storage_key)
    except Exception:
        return ""
