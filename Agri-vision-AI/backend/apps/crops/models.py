from django.db import models

from core.models import TimeStampedModel


class Crop(TimeStampedModel):
    class Category(models.TextChoices):
        CEREAL = "CEREAL", "Cereal"
        PULSE = "PULSE", "Pulse"
        OILSEED = "OILSEED", "Oilseed"
        FRUIT = "FRUIT", "Fruit"
        VEGETABLE = "VEGETABLE", "Vegetable"
        FIBER = "FIBER", "Fiber"
        SPICE = "SPICE", "Spice"
        CASH = "CASH", "Cash crop"
        OTHER = "OTHER", "Other"

    name = models.CharField(max_length=120, unique=True)
    scientific_name = models.CharField(max_length=160, blank=True)
    category = models.CharField(max_length=24, choices=Category.choices, default=Category.OTHER)
    season = models.CharField(max_length=80, blank=True)
    duration_days = models.PositiveIntegerField(null=True, blank=True)
    ideal_temperature_min = models.FloatField(null=True, blank=True)
    ideal_temperature_max = models.FloatField(null=True, blank=True)
    ideal_rainfall_min = models.FloatField(null=True, blank=True)
    ideal_rainfall_max = models.FloatField(null=True, blank=True)
    ideal_ph_min = models.FloatField(null=True, blank=True)
    ideal_ph_max = models.FloatField(null=True, blank=True)
    nitrogen_requirement = models.FloatField(null=True, blank=True)
    phosphorus_requirement = models.FloatField(null=True, blank=True)
    potassium_requirement = models.FloatField(null=True, blank=True)
    water_requirement_mm = models.FloatField(null=True, blank=True)
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to="crops/", blank=True, null=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name
