from django.urls import path

from . import views

urlpatterns = [
    path("qr/<str:code>/", views.QRResolveView.as_view(), name="qr-resolve"),
]
