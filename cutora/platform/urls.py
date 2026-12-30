from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register(r"users", views.PlatformUserViewSet, basename="platform-users")
router.register(r"categories", views.PlatformCategoryViewSet, basename="platform-categories")
router.register(r"style-library", views.PlatformStyleLibraryViewSet, basename="platform-style-library")

urlpatterns = [
    path("shops/", views.PlatformShopListView.as_view(), name="platform-shops"),
    path("shops/<uuid:pk>/approve/", views.PlatformShopApproveView.as_view(), name="platform-shop-approve"),
    path("shops/<uuid:pk>/suspend/", views.PlatformShopSuspendView.as_view(), name="platform-shop-suspend"),
    path("ai-config/", views.PlatformAIConfigView.as_view(), name="platform-ai-config"),
    path("audit-log/", views.PlatformAuditLogView.as_view(), name="platform-audit-log"),
    path("metrics/", views.PlatformMetricsView.as_view(), name="platform-metrics"),
    path("branding/", views.PlatformBrandingView.as_view(), name="platform-branding"),
    path("", include(router.urls)),
]
