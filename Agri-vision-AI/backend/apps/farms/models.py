from django.db import models

from core.models import TimeStampedModel


class Farm(TimeStampedModel):
    class SoilType(models.TextChoices):
        CLAY = "CLAY", "Clay"
        SANDY = "SANDY", "Sandy"
        LOAMY = "LOAMY", "Loamy"
        SILTY = "SILTY", "Silty"
        PEATY = "PEATY", "Peaty"
        CHALKY = "CHALKY", "Chalky"
        RED = "RED", "Red"
        BLACK = "BLACK", "Black"
        ALLUVIAL = "ALLUVIAL", "Alluvial"
        LATERITE = "LATERITE", "Laterite"
        MIXED = "MIXED", "Mixed"
        OTHER = "OTHER", "Other"

    class IrrigationType(models.TextChoices):
        RAINFED = "RAINFED", "Rainfed"
        DRIP = "DRIP", "Drip"
        SPRINKLER = "SPRINKLER", "Sprinkler"
        FLOOD = "FLOOD", "Flood"
        CANAL = "CANAL", "Canal"
        BOREHOLE = "BOREHOLE", "Borehole"
        OTHER = "OTHER", "Other"

    class OwnershipType(models.TextChoices):
        OWNED = "OWNED", "Owned"
        LEASED = "LEASED", "Leased"
        SHARED = "SHARED", "Shared"
        COMMUNITY = "COMMUNITY", "Community"

    owner = models.ForeignKey(
        "farmers.FarmerProfile",
        on_delete=models.CASCADE,
        related_name="farms",
    )
    name = models.CharField(max_length=180)
    location_name = models.CharField(max_length=255)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    area_hectares = models.DecimalField(max_digits=12, decimal_places=2)
    soil_type = models.CharField(max_length=24, choices=SoilType.choices, default=SoilType.LOAMY)
    irrigation_type = models.CharField(
        max_length=24,
        choices=IrrigationType.choices,
        default=IrrigationType.RAINFED,
    )
    water_source = models.CharField(max_length=120, blank=True)
    ownership_type = models.CharField(
        max_length=24,
        choices=OwnershipType.choices,
        default=OwnershipType.OWNED,
    )
    established_date = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.owner.full_name})"


class CropHistory(TimeStampedModel):
    farm = models.ForeignKey(Farm, on_delete=models.CASCADE, related_name="crop_history")
    crop = models.ForeignKey("crops.Crop", on_delete=models.PROTECT, related_name="farm_history")
    season = models.CharField(max_length=40)
    year = models.PositiveIntegerField()
    area_hectares = models.DecimalField(max_digits=12, decimal_places=2)
    yield_amount = models.DecimalField(max_digits=14, decimal_places=3, null=True, blank=True)
    production_amount = models.DecimalField(max_digits=14, decimal_places=3, null=True, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-year", "-created_at"]
        verbose_name_plural = "crop histories"

    def __str__(self):
        return f"{self.farm.name} - {self.crop.name} - {self.year}"
