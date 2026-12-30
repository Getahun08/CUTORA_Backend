from django.shortcuts import get_object_or_404
from rest_framework import viewsets

from cutora.shops.models import Shop, ShopMembership


class ShopScopedViewSet(viewsets.GenericViewSet):
    """Base viewset that scopes queries to the shop in the URL."""

    def get_shop(self):
        shop_id = self.kwargs["shop_id"]
        return get_object_or_404(Shop, id=shop_id, status="ACTIVE")

    def get_membership(self):
        shop = self.get_shop()
        return get_object_or_404(
            ShopMembership,
            shop=shop,
            user=self.request.user,
            is_active=True,
        )

    def get_queryset(self):
        qs = super().get_queryset()
        shop_id = self.kwargs.get("shop_id")
        if shop_id:
            qs = qs.filter(shop_id=shop_id)
        return qs
