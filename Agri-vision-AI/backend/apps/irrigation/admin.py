from django.contrib import admin

from apps.irrigation.models import IrrigationRecommendation, WaterUsage


@admin.register(IrrigationRecommendation)
class IrrigationRecommendationAdmin(admin.ModelAdmin):
    list_display = ("farm", "crop_stage", "soil_moisture_percent", "net_water_requirement_mm", "created_at")
    list_filter = ("frequency_days", "crop_stage")
    search_fields = ("farm__name", "crop__name")


@admin.register(WaterUsage)
class WaterUsageAdmin(admin.ModelAdmin):
    list_display = ("farm", "usage_date", "liters", "source")
    list_filter = ("usage_date", "source")
    search_fields = ("farm__name", "source")
