from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register(
    r"(?P<shop_id>[0-9a-f-]+)/barbers/(?P<barber_id>[0-9a-f-]+)/time-off",
    views.StaffTimeOffViewSet,
    basename="staff-time-off",
)
router.register(
    r"(?P<shop_id>[0-9a-f-]+)/services",
    views.StaffServiceViewSet,
    basename="staff-services",
)

urlpatterns = [
    path("<uuid:shop_id>/schedule/", views.StaffScheduleView.as_view(), name="staff-schedule"),
    path(
        "<uuid:shop_id>/reservations/<uuid:pk>/<str:action_name>/",
        views.StaffReservationActionView.as_view(),
        name="staff-reservation-action",
    ),
    path(
        "<uuid:shop_id>/barbers/<uuid:barber_id>/availability/",
        views.StaffBarberAvailabilityView.as_view(),
        name="staff-barber-availability",
    ),
    path(
        "<uuid:shop_id>/barbers/<uuid:barber_id>/availability/<uuid:pk>/",
        views.StaffBarberAvailabilityDetailView.as_view(),
        name="staff-barber-availability-detail",
    ),
    path("", include(router.urls)),
]
