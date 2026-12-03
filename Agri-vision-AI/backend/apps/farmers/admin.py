from django.contrib import admin

from apps.farmers.models import FarmerProfile


@admin.register(FarmerProfile)
class FarmerProfileAdmin(admin.ModelAdmin):
    list_display = ("full_name", "user", "district", "state", "primary_crop", "is_verified")
    search_fields = ("full_name", "user__username", "user__email", "district", "state")
    list_filter = ("is_verified", "state", "gender")
