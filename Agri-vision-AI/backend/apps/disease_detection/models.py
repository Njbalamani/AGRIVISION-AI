from django.conf import settings
from django.db import models

from core.models import TimeStampedModel
from core.utils import image_upload_path


class DiseaseInfo(TimeStampedModel):
    class Severity(models.TextChoices):
        LOW = "LOW", "Low"
        MODERATE = "MODERATE", "Moderate"
        HIGH = "HIGH", "High"
        UNKNOWN = "UNKNOWN", "Unknown"

    label = models.CharField(max_length=160, unique=True)
    crop_name = models.CharField(max_length=120)
    disease_name = models.CharField(max_length=160)
    is_healthy = models.BooleanField(default=False)
    description = models.TextField(blank=True)
    symptoms = models.TextField(blank=True)
    prevention = models.TextField(blank=True)
    treatment = models.TextField(blank=True)
    severity = models.CharField(max_length=20, choices=Severity.choices, default=Severity.UNKNOWN)
    source_reference = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["crop_name", "disease_name"]
        verbose_name_plural = "disease info"

    def __str__(self):
        return self.label


class DiseaseDetection(TimeStampedModel):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        COMPLETED = "COMPLETED", "Completed"
        FAILED = "FAILED", "Failed"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="disease_detections",
    )
    farm = models.ForeignKey(
        "farms.Farm",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="disease_detections",
    )
    crop = models.ForeignKey(
        "crops.Crop",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="disease_detections",
    )
    model = models.ForeignKey(
        "ml_models.MLModel",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="disease_detections",
    )
    image = models.ImageField(upload_to=image_upload_path)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    predicted_label = models.CharField(max_length=160, blank=True)
    crop_name = models.CharField(max_length=120, blank=True)
    disease_name = models.CharField(max_length=160, blank=True)
    confidence = models.FloatField(null=True, blank=True)
    is_healthy = models.BooleanField(null=True, blank=True)
    top_predictions = models.JSONField(default=list, blank=True)
    recommendations = models.JSONField(default=list, blank=True)
    error_message = models.CharField(max_length=500, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user_id} - {self.predicted_label or self.status}"
