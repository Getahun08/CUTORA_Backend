from django.urls import path

from . import views

urlpatterns = [
    path("", views.OrderCreateView.as_view(), name="order-create"),
    path("<uuid:pk>/cancel/", views.OrderCancelView.as_view(), name="order-cancel"),
]
