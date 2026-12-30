from django.urls import path

from . import views

urlpatterns = [
    path("reservations/", views.CustomerReservationListView.as_view(), name="customer-reservations"),
]
