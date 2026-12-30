from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register(r"(?P<shop_id>[0-9a-f-]+)/members", views.StaffMemberViewSet, basename="staff-members")

urlpatterns = [
    path("<uuid:shop_id>/", views.StaffShopView.as_view(), name="staff-shop-detail"),
    path("<uuid:shop_id>/logo/", views.StaffShopLogoView.as_view(), name="staff-shop-logo"),
    path("<uuid:shop_id>/hours/", views.StaffShopHoursView.as_view(), name="staff-shop-hours"),
    path("<uuid:shop_id>/hours/<uuid:pk>/", views.StaffShopHoursUpdateView.as_view(), name="staff-shop-hours-detail"),
    path("<uuid:shop_id>/dashboard/", views.StaffDashboardView.as_view(), name="staff-dashboard"),
    path("", include(router.urls)),
]
