from django.urls import path

from . import views

urlpatterns = [
    path("<slug:slug>/hairstyles/", views.PublicHairstyleListView.as_view(), name="public-hairstyle-list"),
    path("<slug:slug>/hairstyles/<uuid:pk>/", views.PublicHairstyleDetailView.as_view(), name="public-hairstyle-detail"),
]
