from django.core.exceptions import ImproperlyConfigured

from .base import *  # noqa: F401, F403

DEBUG = True
ALLOWED_HOSTS = ["*"]

SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False

CORS_ALLOW_ALL_ORIGINS = True
# Django rejects any POST whose Origin is not listed here, so opening the app
# via the machine's LAN address (Next prints one as "Network:") fails with
# "Origin checking failed ... does not match any trusted origins".
# Collect loopback plus this machine's own IPv4 addresses, on both dev ports.
def _dev_origins():
    import socket

    hosts = ["localhost", "127.0.0.1"]
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ip = info[4][0]
            if ip not in hosts:
                hosts.append(ip)
    except OSError:
        pass

    # Next silently falls back to 3001, 3002, ... when a port is taken, and a
    # mismatch here shows up as an opaque 403 "Origin checking failed".
    ports = list(range(3000, 3011)) + [8000]
    origins = [f"http://{h}:{port}" for h in hosts for port in ports]
    extra = os.environ.get("CSRF_EXTRA_ORIGINS", "")
    origins += [o.strip() for o in extra.split(",") if o.strip()]
    return origins


CSRF_TRUSTED_ORIGINS = _dev_origins()

if os.environ.get("DATABASE_URL"):
    pass  # base.py already parsed DATABASE_URL
elif os.environ.get("DB_HOST"):
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": os.environ.get("DB_NAME", "cutora"),
            "USER": os.environ.get("DB_USER", "cutora"),
            "PASSWORD": os.environ.get("DB_PASSWORD", "cutora"),
            "HOST": os.environ.get("DB_HOST", "localhost"),
            "PORT": os.environ.get("DB_PORT", "5432"),
        }
    }
else:
    # No SQLite fallback. The models use django.contrib.postgres (ArrayField)
    # and ADR-007 relies on a btree_gist exclusion constraint, so SQLite cannot
    # run this project. Falling back silently just produced an empty throwaway
    # database and errors like "no such table: axes_accessattempt" that look
    # like application bugs. Fail loudly instead.
    raise ImproperlyConfigured(
        "No database configured. Load the dev environment first:\n"
        "    . .\\dev.ps1        (note the leading dot and space)\n"
        "which sets DATABASE_URL to the Neon instance. Set DB_HOST instead to "
        "use a local PostgreSQL server."
    )

# ── Email ────────────────────────────────────────────────────────────────
# Set GMAIL_USER + GMAIL_APP_PASSWORD to deliver real mail through Gmail
# (verification links, password resets). Without them, mail is printed to this
# console instead, so dev still works with no credentials configured.
#
# GMAIL_APP_PASSWORD is a Google *App Password* (16 chars), NOT your account
# password: Google Account -> Security -> 2-Step Verification -> App passwords.
# Gmail rejects a From address that is not the authenticated account, so
# DEFAULT_FROM_EMAIL is pinned to GMAIL_USER here.
_gmail_user = os.environ.get("GMAIL_USER", "").strip()
_gmail_password = os.environ.get("GMAIL_APP_PASSWORD", "").replace(" ", "")

# A Google App Password is always exactly 16 characters. Anything else is a
# regular account password or a truncated paste, and Gmail will refuse it --
# which would turn every signup and password-reset into a 500 instead of a
# delivered email. Fall back to the console loudly rather than fail at send.
if _gmail_user and _gmail_password and len(_gmail_password) != 16:
    import warnings

    warnings.warn(
        f"GMAIL_APP_PASSWORD is {len(_gmail_password)} characters; a Google App "
        "Password is 16. Falling back to console email. Create one at "
        "Google Account -> Security -> 2-Step Verification -> App passwords.",
        stacklevel=1,
    )
    _gmail_password = ""

if _gmail_user and _gmail_password:
    EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
    EMAIL_HOST = "smtp.gmail.com"
    EMAIL_PORT = 587
    EMAIL_USE_TLS = True
    EMAIL_USE_SSL = False
    EMAIL_HOST_USER = _gmail_user
    EMAIL_HOST_PASSWORD = _gmail_password
    EMAIL_TIMEOUT = 20
    DEFAULT_FROM_EMAIL = f"CUTORA <{_gmail_user}>"
    SERVER_EMAIL = _gmail_user
else:
    EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

# Local dev only: a fresh signup is logged in straight away instead of being
# held at a "verify your email" wall. The confirmation email is still produced
# (it prints to the runserver console), so the verification flow can still be
# exercised on purpose -- it just is not a gate. base.py keeps "mandatory", so
# staging and production are unaffected.
ACCOUNT_EMAIL_VERIFICATION = "optional"

CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True

# Uploaded files need a URL as well as a location: without base_url,
# storage.url() returned a bare "/platform/x.jpg" that nothing served, so
# every uploaded image 404'd. config/urls.py serves MEDIA_URL while DEBUG.
# Absolute, because the SPA runs on another origin in development and a
# root-relative media path would resolve against the frontend.
PUBLIC_MEDIA_BASE_URL = os.environ.get(
    "PUBLIC_MEDIA_BASE_URL", "http://localhost:8000/media"
)

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

STORAGES["default"] = {
    "BACKEND": "django.core.files.storage.FileSystemStorage",
    "OPTIONS": {"location": str(MEDIA_ROOT), "base_url": MEDIA_URL},
}
STORAGES["private"] = {
    "BACKEND": "django.core.files.storage.FileSystemStorage",
    "OPTIONS": {"location": str(MEDIA_ROOT / "private")},
}
STORAGES["staticfiles"] = {
    "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage",
}
