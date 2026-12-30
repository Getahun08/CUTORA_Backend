from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register(r"(?P<shop_id>[0-9a-f-]+)/qr-codes", views.StaffQRCodeViewSet, basename="staff-qr-codes")

urlpatterns = [
    path("", include(router.urls)),
]
