from django.conf import settings
from django.db import models

from core.models import TimeStampedModel


class IrrigationRecommendation(TimeStampedModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="irrigation_recommendations",
    )
    farm = models.ForeignKey(
        "farms.Farm",
        on_delete=models.CASCADE,
        related_name="irrigation_recommendations",
    )
    crop = models.ForeignKey(
        "crops.Crop",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="irrigation_recommendations",
    )
    crop_stage = models.CharField(max_length=60, blank=True)
    soil_moisture_percent = models.FloatField()
    temperature_c = models.FloatField()
    rainfall_mm = models.FloatField()
    area_hectares = models.FloatField()
    reference_et0_mm_day = models.FloatField()
    crop_coefficient = models.FloatField()
    net_water_requirement_mm = models.FloatField()
    recommended_total_liters = models.FloatField()
    recommended_liters_per_hectare = models.FloatField()
    frequency_days = models.PositiveSmallIntegerField(default=1)
    schedule = models.JSONField(default=list, blank=True)
    water_usage_liters = models.FloatField(default=0)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.farm.name} - {self.created_at:%Y-%m-%d}"


class WaterUsage(TimeStampedModel):
    farm = models.ForeignKey("farms.Farm", on_delete=models.CASCADE, related_name="water_usage")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="water_usage",
    )
    usage_date = models.DateField()
    liters = models.FloatField()
    source = models.CharField(max_length=120, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-usage_date", "-created_at"]

    def __str__(self):
        return f"{self.farm.name} - {self.usage_date} - {self.liters}L"
