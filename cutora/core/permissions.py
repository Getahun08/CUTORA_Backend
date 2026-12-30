from rest_framework.permissions import BasePermission


class IsCustomer(BasePermission):
    def has_permission(self, request, view):
        return (
            request.user.is_authenticated
            and hasattr(request.user, "customer_profile")
        )


class IsBarber(BasePermission):
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        shop_id = view.kwargs.get("shop_id")
        if not shop_id:
            return False
        return request.user.memberships.filter(
            shop_id=shop_id, role="BARBER", is_active=True
        ).exists()


class IsShopAdmin(BasePermission):
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        shop_id = view.kwargs.get("shop_id")
        if not shop_id:
            return False
        return request.user.memberships.filter(
            shop_id=shop_id, role="SHOP_ADMIN", is_active=True
        ).exists()


class IsShopMember(BasePermission):
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        shop_id = view.kwargs.get("shop_id")
        if not shop_id:
            return False
        return request.user.memberships.filter(
            shop_id=shop_id, is_active=True
        ).exists()


class IsSuperAdmin(BasePermission):
    def has_permission(self, request, view):
        return (
            request.user.is_authenticated
            and request.user.platform_role == "SUPER_ADMIN"
        )


class IsBarberOrShopAdmin(BasePermission):
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        shop_id = view.kwargs.get("shop_id")
        if not shop_id:
            return False
        return request.user.memberships.filter(
            shop_id=shop_id, role__in=["BARBER", "SHOP_ADMIN"], is_active=True
        ).exists()
