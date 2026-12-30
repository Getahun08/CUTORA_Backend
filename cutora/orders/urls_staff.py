from django.urls import path

from . import views

urlpatterns = [
    path("<uuid:shop_id>/orders/", views.StaffOrderListView.as_view(), name="staff-orders"),
    path("<uuid:shop_id>/orders/<uuid:pk>/", views.StaffOrderDetailView.as_view(), name="staff-order-detail"),
    path(
        "<uuid:shop_id>/orders/<uuid:pk>/<str:action_name>/",
        views.StaffOrderActionView.as_view(),
        name="staff-order-action",
    ),
]
