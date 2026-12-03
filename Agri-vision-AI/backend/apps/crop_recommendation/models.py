from django.conf import settings
from django.db import models

from core.models import TimeStampedModel


class CropRecommendation(TimeStampedModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="crop_recommendations",
    )
    farm = models.ForeignKey(
        "farms.Farm",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="crop_recommendations",
    )
    model = models.ForeignKey(
        "ml_models.MLModel",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="crop_recommendations",
    )
    nitrogen = models.FloatField()
    phosphorus = models.FloatField()
    potassium = models.FloatField()
    temperature = models.FloatField()
    humidity = models.FloatField()
    soil_ph = models.FloatField()
    rainfall = models.FloatField()
    recommended_crop = models.CharField(max_length=120)
    confidence = models.FloatField()
    top_predictions = models.JSONField(default=list, blank=True)
    input_factors = models.JSONField(default=list, blank=True)
    explanation = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.recommended_crop} ({self.confidence:.2%})"
