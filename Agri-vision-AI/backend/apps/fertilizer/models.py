from django.conf import settings
from django.db import models

from core.models import TimeStampedModel


class FertilizerRecommendation(TimeStampedModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="fertilizer_recommendations",
    )
    farm = models.ForeignKey(
        "farms.Farm",
        on_delete=models.CASCADE,
        related_name="fertilizer_recommendations",
    )
    crop = models.ForeignKey(
        "crops.Crop",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="fertilizer_recommendations",
    )
    soil_test = models.ForeignKey(
        "soil_analysis.SoilTest",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="fertilizer_recommendations",
    )
    nitrogen = models.FloatField()
    phosphorus = models.FloatField()
    potassium = models.FloatField()
    soil_ph = models.FloatField()
    area_hectares = models.FloatField()
    deficiencies = models.JSONField(default=list, blank=True)
    recommendations = models.JSONField(default=list, blank=True)
    estimated_quantities = models.JSONField(default=dict, blank=True)
    disclaimer = models.TextField(blank=True)
    is_lab_confirmed = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.farm.name} - {self.created_at:%Y-%m-%d}"


class FertilizerApplication(TimeStampedModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="fertilizer_applications",
    )
    farm = models.ForeignKey("farms.Farm", on_delete=models.CASCADE, related_name="fertilizer_applications")
    crop = models.ForeignKey("crops.Crop", on_delete=models.SET_NULL, null=True, blank=True)
    product_name = models.CharField(max_length=180)
    quantity_kg = models.FloatField()
    applied_on = models.DateField()
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-applied_on", "-created_at"]

    def __str__(self):
        return f"{self.product_name} - {self.farm.name}"
