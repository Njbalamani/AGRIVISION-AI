from django.conf import settings
from django.db import models

from core.models import TimeStampedModel


class SoilTest(TimeStampedModel):
    class Source(models.TextChoices):
        SELF_REPORTED = "SELF_REPORTED", "Farmer-reported / sensor estimate"
        LAB_CONFIRMED = "LAB_CONFIRMED", "Laboratory-confirmed"
        EXPERT_ASSESSMENT = "EXPERT_ASSESSMENT", "Expert assessment"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="soil_tests",
    )
    farm = models.ForeignKey(
        "farms.Farm",
        on_delete=models.CASCADE,
        related_name="soil_tests",
    )
    sampled_on = models.DateField()
    source = models.CharField(max_length=32, choices=Source.choices, default=Source.SELF_REPORTED)
    lab_name = models.CharField(max_length=180, blank=True)
    report_file = models.FileField(upload_to="soil_reports/", blank=True, null=True)
    soil_ph = models.FloatField()
    nitrogen = models.FloatField()
    phosphorus = models.FloatField()
    potassium = models.FloatField()
    organic_carbon = models.FloatField(null=True, blank=True)
    moisture_percent = models.FloatField(null=True, blank=True)
    electrical_conductivity = models.FloatField(null=True, blank=True)
    assessment = models.JSONField(default=dict, blank=True)
    fertilizer_support = models.JSONField(default=dict, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-sampled_on", "-created_at"]

    def __str__(self):
        return f"{self.farm.name} - {self.sampled_on}"
