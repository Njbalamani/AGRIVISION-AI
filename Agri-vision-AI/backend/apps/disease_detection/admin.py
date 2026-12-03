from django.contrib import admin

from apps.disease_detection.models import DiseaseDetection, DiseaseInfo


@admin.register(DiseaseInfo)
class DiseaseInfoAdmin(admin.ModelAdmin):
    list_display = ("label", "crop_name", "disease_name", "severity", "is_healthy")
    list_filter = ("crop_name", "severity", "is_healthy")
    search_fields = ("label", "crop_name", "disease_name")


@admin.register(DiseaseDetection)
class DiseaseDetectionAdmin(admin.ModelAdmin):
    list_display = ("user", "predicted_label", "confidence", "is_healthy", "status", "created_at")
    list_filter = ("status", "is_healthy", "crop_name")
    search_fields = ("user__username", "predicted_label", "disease_name")
