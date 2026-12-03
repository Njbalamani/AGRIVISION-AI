from django.conf import settings
from django.db import models

from core.models import TimeStampedModel


class MLModel(TimeStampedModel):
    class Task(models.TextChoices):
        CROP_RECOMMENDATION = "CROP_RECOMMENDATION", "Crop recommendation"
        YIELD_PREDICTION = "YIELD_PREDICTION", "Yield prediction"
        DISEASE_DETECTION = "DISEASE_DETECTION", "Disease detection"

    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", "Active"
        INACTIVE = "INACTIVE", "Inactive"
        FAILED = "FAILED", "Failed"

    name = models.CharField(max_length=160)
    version = models.CharField(max_length=40)
    task = models.CharField(max_length=40, choices=Task.choices)
    algorithm = models.CharField(max_length=160)
    artifact_path = models.CharField(max_length=500)
    preprocessor_path = models.CharField(max_length=500, blank=True)
    label_encoder_path = models.CharField(max_length=500, blank=True)
    metrics = models.JSONField(default=dict, blank=True)
    dataset_info = models.JSONField(default=dict, blank=True)
    features = models.JSONField(default=list, blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.INACTIVE)
    is_active = models.BooleanField(default=False)
    trained_at = models.DateTimeField(null=True, blank=True)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ["task", "-trained_at", "-created_at"]
        unique_together = ("name", "version")

    def __str__(self):
        return f"{self.name} v{self.version}"


class TrainingRun(TimeStampedModel):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        RUNNING = "RUNNING", "Running"
        COMPLETED = "COMPLETED", "Completed"
        FAILED = "FAILED", "Failed"

    model = models.ForeignKey(
        MLModel,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="training_runs",
    )
    task = models.CharField(max_length=40, choices=MLModel.Task.choices)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    dataset_version = models.CharField(max_length=120, blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    metrics = models.JSONField(default=dict, blank=True)
    parameters = models.JSONField(default=dict, blank=True)
    logs = models.TextField(blank=True)
    artifact_path = models.CharField(max_length=500, blank=True)
    triggered_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="training_runs",
    )

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.task} - {self.status}"


class PredictionLog(TimeStampedModel):
    model = models.ForeignKey(
        MLModel,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="prediction_logs",
    )
    task = models.CharField(max_length=40, choices=MLModel.Task.choices)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="prediction_logs",
    )
    input_data = models.JSONField(default=dict, blank=True)
    output_data = models.JSONField(default=dict, blank=True)
    latency_ms = models.FloatField(null=True, blank=True)
    success = models.BooleanField(default=True)
    error_message = models.CharField(max_length=500, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.task} - {self.success}"
