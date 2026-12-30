from django.utils import timezone
from rest_framework import generics, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import CustomerProfile, User
from .serializers import MeExportSerializer, MeSerializer


class MeView(generics.RetrieveUpdateAPIView):
    serializer_class = MeSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user


class MeExportView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        serializer = MeExportSerializer(request.user)
        return Response(serializer.data)


class MeDeleteView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def delete(self, request):
        user = request.user
        user.deleted_at = timezone.now()
        user.is_active = False
        user.email = f"deleted_{user.id}@deleted.cutora.com"
        user.name = "Deleted User"
        user.phone = ""
        user.save()

        if hasattr(user, "customer_profile"):
            user.customer_profile.delete()

        from cutora.ai.models import AISession

        AISession.objects.filter(customer=user.customer_profile if hasattr(user, "customer_profile") else None).delete()

        from django.contrib.sessions.models import Session

        Session.objects.filter(session_key=request.session.session_key).delete()

        return Response(status=status.HTTP_204_NO_CONTENT)
