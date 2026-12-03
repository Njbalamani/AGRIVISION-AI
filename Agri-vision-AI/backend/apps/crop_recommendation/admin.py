from django.contrib import admin

from apps.crop_recommendation.models import CropRecommendation


@admin.register(CropRecommendation)
class CropRecommendationAdmin(admin.ModelAdmin):
    list_display = ("user", "recommended_crop", "confidence", "created_at")
    search_fields = ("user__username", "recommended_crop")
    readonly_fields = ("created_at", "updated_at")
