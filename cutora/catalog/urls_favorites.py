from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register(r"favorites", views.FavoriteViewSet, basename="favorites")

urlpatterns = [
    path("", include(router.urls)),
]
