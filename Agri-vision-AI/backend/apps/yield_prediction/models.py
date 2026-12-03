from django.conf import settings
from django.db import models

from core.models import TimeStampedModel


class YieldPrediction(TimeStampedModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="yield_predictions",
    )
    farm = models.ForeignKey(
        "farms.Farm",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="yield_predictions",
    )
    crop = models.ForeignKey(
        "crops.Crop",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="yield_predictions",
    )
    model = models.ForeignKey(
        "ml_models.MLModel",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="yield_predictions",
    )
    crop_name = models.CharField(max_length=120)
    season = models.CharField(max_length=60)
    state = models.CharField(max_length=100)
    year = models.PositiveIntegerField()
    area_hectares = models.FloatField()
    rainfall = models.FloatField()
    temperature = models.FloatField()
    humidity = models.FloatField()
    nitrogen = models.FloatField()
    phosphorus = models.FloatField()
    potassium = models.FloatField()
    soil_ph = models.FloatField()
    fertilizer = models.FloatField()
    pesticide = models.FloatField()
    historical_yield = models.FloatField(null=True, blank=True)
    predicted_yield = models.FloatField()
    unit = models.CharField(max_length=40, default="tonnes/hectare")
    confidence_low = models.FloatField(null=True, blank=True)
    confidence_high = models.FloatField(null=True, blank=True)
    features_used = models.JSONField(default=list, blank=True)
    model_metrics = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.crop_name} {self.year} - {self.predicted_yield:.3f}"


class ActualYieldRecord(TimeStampedModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="actual_yields",
    )
    farm = models.ForeignKey(
        "farms.Farm",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="actual_yields",
    )
    crop = models.ForeignKey(
        "crops.Crop",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="actual_yields",
    )
    crop_name = models.CharField(max_length=120)
    season = models.CharField(max_length=60)
    year = models.PositiveIntegerField()
    area_hectares = models.FloatField()
    actual_yield = models.FloatField()
    unit = models.CharField(max_length=40, default="tonnes/hectare")
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-year", "-created_at"]
        unique_together = ("user", "crop_name", "season", "year", "farm")

    def __str__(self):
        return f"{self.crop_name} {self.year} - {self.actual_yield}"
