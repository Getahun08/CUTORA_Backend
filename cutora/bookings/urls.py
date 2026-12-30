from django.urls import path

from . import views

urlpatterns = [
    path("", views.ReservationCreateView.as_view(), name="reservation-create"),
    path("<uuid:pk>/cancel/", views.ReservationCancelView.as_view(), name="reservation-cancel"),
    path("<uuid:pk>/reschedule-request/", views.ReservationRescheduleRequestView.as_view(), name="reservation-reschedule-request"),
]
