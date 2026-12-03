from django.contrib import admin

from apps.ml_models.models import MLModel, PredictionLog, TrainingRun


@admin.register(MLModel)
class MLModelAdmin(admin.ModelAdmin):
    list_display = ("name", "version", "task", "status", "is_active", "trained_at")
    list_filter = ("task", "status", "is_active")
    search_fields = ("name", "algorithm", "version")


@admin.register(TrainingRun)
class TrainingRunAdmin(admin.ModelAdmin):
    list_display = ("task", "status", "started_at", "completed_at", "created_at")
    list_filter = ("task", "status")


@admin.register(PredictionLog)
class PredictionLogAdmin(admin.ModelAdmin):
    list_display = ("task", "model", "user", "success", "latency_ms", "created_at")
    list_filter = ("task", "success")
    search_fields = ("user__username", "model__name")
