from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register(r"(?P<shop_id>[0-9a-f-]+)/hairstyles", views.StaffHairstyleViewSet, basename="staff-hairstyles")
router.register(r"(?P<shop_id>[0-9a-f-]+)/categories", views.StaffCategoryViewSet, basename="staff-categories")

urlpatterns = [
    path("", include(router.urls)),
]
