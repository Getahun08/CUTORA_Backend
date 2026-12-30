from django.urls import path

from . import views

urlpatterns = [
    path("<slug:slug>/", views.ShopPublicView.as_view(), name="shop-public-detail"),
    path("<slug:slug>/barbers/", views.ShopBarberListView.as_view(), name="shop-public-barbers"),
]
