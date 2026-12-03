from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from apps.accounts.models import User, UserActivity


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ("username", "email", "role", "is_active", "is_verified", "date_joined")
    list_filter = ("role", "is_active", "is_verified", "is_staff")
    fieldsets = BaseUserAdmin.fieldsets + (
        ("AgriVision profile", {"fields": ("role", "phone", "address", "district", "state", "country", "postal_code", "profile_image", "is_verified")}),
    )
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ("AgriVision profile", {"fields": ("role", "email", "phone")}),
    )


@admin.register(UserActivity)
class UserActivityAdmin(admin.ModelAdmin):
    list_display = ("user", "activity_type", "description", "ip_address", "created_at")
    list_filter = ("activity_type",)
    search_fields = ("description", "user__username", "user__email")
    readonly_fields = ("created_at", "updated_at")
