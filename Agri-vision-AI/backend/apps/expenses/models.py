from django.conf import settings
from django.db import models

from core.models import TimeStampedModel


class Expense(TimeStampedModel):
    class Category(models.TextChoices):
        SEED = "SEED", "Seed"
        FERTILIZER = "FERTILIZER", "Fertilizer"
        PESTICIDE = "PESTICIDE", "Pesticide"
        IRRIGATION = "IRRIGATION", "Irrigation"
        LABOR = "LABOR", "Labor"
        EQUIPMENT = "EQUIPMENT", "Equipment"
        TRANSPORT = "TRANSPORT", "Transport"
        OTHER = "OTHER", "Other"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="expenses")
    farm = models.ForeignKey("farms.Farm", on_delete=models.SET_NULL, null=True, blank=True, related_name="expenses")
    crop = models.ForeignKey("crops.Crop", on_delete=models.SET_NULL, null=True, blank=True, related_name="expenses")
    category = models.CharField(max_length=24, choices=Category.choices)
    season = models.CharField(max_length=60)
    expense_date = models.DateField()
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    description = models.CharField(max_length=255, blank=True)
    quantity = models.FloatField(null=True, blank=True)
    unit = models.CharField(max_length=40, blank=True)
    vendor = models.CharField(max_length=180, blank=True)
    receipt = models.FileField(upload_to="receipts/", blank=True, null=True)

    class Meta:
        ordering = ["-expense_date", "-created_at"]

    def __str__(self):
        return f"{self.category} - {self.amount}"


class Revenue(TimeStampedModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="revenues")
    farm = models.ForeignKey("farms.Farm", on_delete=models.SET_NULL, null=True, blank=True, related_name="revenues")
    crop = models.ForeignKey("crops.Crop", on_delete=models.SET_NULL, null=True, blank=True, related_name="revenues")
    season = models.CharField(max_length=60)
    revenue_date = models.DateField()
    quantity = models.FloatField()
    unit = models.CharField(max_length=40, default="kg")
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    buyer = models.CharField(max_length=180, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-revenue_date", "-created_at"]

    def __str__(self):
        return f"{self.crop_id or 'Revenue'} - {self.amount}"
