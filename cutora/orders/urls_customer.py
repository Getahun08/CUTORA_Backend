from django.urls import path

from . import views

urlpatterns = [
    path("orders/", views.CustomerOrderListView.as_view(), name="customer-orders"),
]
