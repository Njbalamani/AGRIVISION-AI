from django.contrib import admin

from apps.yield_prediction.models import ActualYieldRecord, YieldPrediction


@admin.register(YieldPrediction)
class YieldPredictionAdmin(admin.ModelAdmin):
    list_display = ("crop_name", "season", "year", "predicted_yield", "confidence_low", "confidence_high", "created_at")
    list_filter = ("crop_name", "season", "year", "state")
    search_fields = ("crop_name", "state", "user__username")


@admin.register(ActualYieldRecord)
class ActualYieldRecordAdmin(admin.ModelAdmin):
    list_display = ("crop_name", "season", "year", "actual_yield", "unit", "created_at")
    list_filter = ("crop_name", "season", "year")
    search_fields = ("crop_name", "notes", "user__username")
