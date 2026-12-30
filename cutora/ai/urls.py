from django.urls import path

from . import views

urlpatterns = [
    path("consents/", views.ConsentCreateView.as_view(), name="consent-create"),
    path("consents/<uuid:pk>/", views.ConsentWithdrawView.as_view(), name="consent-withdraw"),
    path("sessions/", views.AISessionCreateView.as_view(), name="ai-session-create"),
    path("sessions/<uuid:pk>/", views.AISessionDetailView.as_view(), name="ai-session-detail"),
    path("sessions/<uuid:pk>/delete/", views.AISessionDeleteView.as_view(), name="ai-session-delete"),
    path("sessions/<uuid:pk>/images/<str:view_name>/link/", views.AIImageLinkView.as_view(), name="ai-image-link"),
]
