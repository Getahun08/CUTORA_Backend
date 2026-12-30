from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("", views.MeView.as_view(), name="me"),
    path("export/", views.MeExportView.as_view(), name="me-export"),
    path("delete/", views.MeDeleteView.as_view(), name="me-delete"),
]
