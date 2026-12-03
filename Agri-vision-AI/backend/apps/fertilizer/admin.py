from django.contrib import admin

from apps.fertilizer.models import FertilizerApplication, FertilizerRecommendation


@admin.register(FertilizerRecommendation)
class FertilizerRecommendationAdmin(admin.ModelAdmin):
    list_display = ("farm", "crop", "soil_ph", "is_lab_confirmed", "created_at")
    list_filter = ("is_lab_confirmed",)
    search_fields = ("farm__name", "crop__name")


@admin.register(FertilizerApplication)
class FertilizerApplicationAdmin(admin.ModelAdmin):
    list_display = ("product_name", "farm", "quantity_kg", "applied_on")
    list_filter = ("applied_on",)
    search_fields = ("product_name", "farm__name")
