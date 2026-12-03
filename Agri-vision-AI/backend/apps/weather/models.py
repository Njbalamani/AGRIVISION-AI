from django.conf import settings
from django.db import models

from core.models import TimeStampedModel


class WeatherSnapshot(TimeStampedModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="weather_snapshots",
    )
    farm = models.ForeignKey(
        "farms.Farm",
        on_delete=models.CASCADE,
        related_name="weather_snapshots",
    )
    source = models.CharField(max_length=80)
    is_sample_data = models.BooleanField(default=False)
    temperature_c = models.FloatField()
    humidity_percent = models.FloatField()
    rainfall_mm = models.FloatField()
    wind_speed_ms = models.FloatField(null=True, blank=True)
    condition = models.CharField(max_length=120, blank=True)
    forecast = models.JSONField(default=list, blank=True)
    alerts = models.JSONField(default=list, blank=True)
    insights = models.JSONField(default=list, blank=True)
    fetched_at = models.DateTimeField()

    class Meta:
        ordering = ["-fetched_at"]

    def __str__(self):
        return f"{self.farm.name} - {self.fetched_at:%Y-%m-%d %H:%M}"
