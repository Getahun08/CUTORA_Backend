from django.urls import path

from . import views

urlpatterns = [
    path("<slug:slug>/services/", views.PublicServiceListView.as_view(), name="public-services"),
    path("<slug:slug>/availability/", views.PublicAvailabilityView.as_view(), name="public-availability"),
]
