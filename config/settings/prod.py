from .base import *  # noqa: F401, F403

DEBUG = False

# "".split(",") is [""], which Django treats as a host entry and then rejects
# every request with DisallowedHost. Filter blanks, and pick up the hostname
# the platform injects (Render sets RENDER_EXTERNAL_HOSTNAME) automatically.
ALLOWED_HOSTS = [h.strip() for h in os.environ.get("ALLOWED_HOSTS", "").split(",") if h.strip()]
_platform_host = os.environ.get("RENDER_EXTERNAL_HOSTNAME") or os.environ.get("PLATFORM_HOSTNAME")
if _platform_host and _platform_host not in ALLOWED_HOSTS:
    ALLOWED_HOSTS.append(_platform_host)

# Behind Render/Fly/Railway/Heroku the app speaks plain HTTP to the platform's
# TLS terminator. Without this Django believes every request is insecure, and
# SECURE_SSL_REDIRECT below sends it to https:// forever -- a redirect loop
# that looks like the app is down.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
USE_X_FORWARDED_HOST = True

# Reuse database connections instead of dialling Neon on every request.
DATABASES["default"]["CONN_MAX_AGE"] = int(os.environ.get("CONN_MAX_AGE", "60"))
DATABASES["default"]["CONN_HEALTH_CHECKS"] = True

# Cookies: the SPA reaches the API through its own origin (the Next rewrites in
# next.config.ts), so "Lax" is correct and safest. If you ever point the
# browser straight at this API on a different site, set COOKIE_SAMESITE=None --
# cross-site cookies also require Secure, which is already on.
_samesite = os.environ.get("COOKIE_SAMESITE", "Lax")
SESSION_COOKIE_SAMESITE = _samesite
CSRF_COOKIE_SAMESITE = _samesite

SECURE_SSL_REDIRECT = True
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_BROWSER_XSS_FILTER = True
X_FRAME_OPTIONS = "DENY"
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"

SESSION_COOKIE_AGE = 14 * 24 * 60 * 60
STAFF_SESSION_COOKIE_AGE = 12 * 60 * 60

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "json": {
            "()": "django.utils.log.ServerFormatter",
            "format": "%(asctime)s %(levelname)s %(name)s %(message)s",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "json",
        },
    },
    "root": {
        "handlers": ["console"],
        "level": "INFO",
    },
    "loggers": {
        "django": {"handlers": ["console"], "level": "WARNING", "propagate": False},
        "cutora": {"handlers": ["console"], "level": "INFO", "propagate": False},
    },
}
