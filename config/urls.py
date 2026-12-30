from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from cutora.core.health import healthz, readyz

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/", include([
        path("public/", include("cutora.qr.urls_public")),
        path("public/shops/", include("cutora.shops.urls_public")),
        path("public/shops/", include("cutora.catalog.urls_public")),
        path("public/shops/", include("cutora.bookings.urls_public")),
        path("me/", include("cutora.accounts.urls")),
        path("me/", include("cutora.catalog.urls_favorites")),
        path("me/", include("cutora.orders.urls_customer")),
        path("me/", include("cutora.bookings.urls_customer")),
        path("me/", include("cutora.notifications.urls")),
        path("ai/", include("cutora.ai.urls")),
        path("orders/", include("cutora.orders.urls")),
        path("reservations/", include("cutora.bookings.urls")),
        path("staff/shops/", include("cutora.shops.urls_staff")),
        path("staff/shops/", include("cutora.orders.urls_staff")),
        path("staff/shops/", include("cutora.bookings.urls_staff")),
        path("staff/shops/", include("cutora.catalog.urls_staff")),
        path("staff/shops/", include("cutora.qr.urls_staff")),
        path("platform/", include("cutora.platform.urls")),
    ])),
    # Headless API (/_allauth/browser/v1/...) — this is what the SPA calls.
    path("_allauth/", include("allauth.headless.urls")),
    # Classic allauth views, kept for email-confirmation links.
    path("accounts/", include("allauth.urls")),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("healthz", healthz, name="healthz"),
    path("readyz", readyz, name="readyz"),
]

# Serve uploaded media from the dev server. In production R2 serves it.
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
