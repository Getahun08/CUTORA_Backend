from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import ConsentRecord, CustomerProfile, User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ["email", "name", "platform_role", "is_active", "date_joined"]
    list_filter = ["platform_role", "is_active", "is_staff"]
    search_fields = ["email", "name"]
    ordering = ["-date_joined"]
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Personal info", {"fields": ("name", "phone")}),
        ("Permissions", {"fields": ("platform_role", "is_active", "is_staff", "is_superuser")}),
        ("Dates", {"fields": ("email_verified_at", "deleted_at")}),
    )
    add_fieldsets = (
        (None, {
            "classes": ("wide",),
            "fields": ("email", "name", "password1", "password2"),
        }),
    )


@admin.register(CustomerProfile)
class CustomerProfileAdmin(admin.ModelAdmin):
    list_display = ["user", "hair_type", "thickness"]


@admin.register(ConsentRecord)
class ConsentRecordAdmin(admin.ModelAdmin):
    list_display = ["user", "purpose", "granted_at", "withdrawn_at"]
    list_filter = ["purpose"]
