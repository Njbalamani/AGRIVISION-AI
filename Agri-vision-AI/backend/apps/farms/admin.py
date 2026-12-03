from django.contrib import admin

from apps.farms.models import CropHistory, Farm


@admin.register(Farm)
class FarmAdmin(admin.ModelAdmin):
    list_display = ("name", "owner", "area_hectares", "soil_type", "irrigation_type", "is_active")
    search_fields = ("name", "location_name", "owner__full_name")
    list_filter = ("soil_type", "irrigation_type", "is_active")


@admin.register(CropHistory)
class CropHistoryAdmin(admin.ModelAdmin):
    list_display = ("farm", "crop", "season", "year", "area_hectares", "yield_amount")
    list_filter = ("season", "year")
    search_fields = ("farm__name", "crop__name")
