from rest_framework import serializers

from apps.ml_models.models import MLModel, PredictionLog, TrainingRun


class MLModelSerializer(serializers.ModelSerializer):
    task_display = serializers.CharField(source="get_task_display", read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = MLModel
        fields = (
            "id",
            "name",
            "version",
            "task",
            "task_display",
            "algorithm",
            "artifact_path",
            "preprocessor_path",
            "label_encoder_path",
            "metrics",
            "dataset_info",
            "features",
            "metadata",
            "status",
            "status_display",
            "is_active",
            "trained_at",
            "description",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "created_at", "updated_at")


class TrainingRunSerializer(serializers.ModelSerializer):
    model_name = serializers.CharField(source="model.name", read_only=True)
    task_display = serializers.CharField(source="get_task_display", read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = TrainingRun
        fields = (
            "id",
            "model",
            "model_name",
            "task",
            "task_display",
            "status",
            "status_display",
            "dataset_version",
            "started_at",
            "completed_at",
            "metrics",
            "parameters",
            "logs",
            "artifact_path",
            "triggered_by",
            "created_at",
        )
        read_only_fields = ("id", "created_at", "triggered_by")


class PredictionLogSerializer(serializers.ModelSerializer):
    user_display = serializers.CharField(source="user.display_name", read_only=True)
    model_name = serializers.CharField(source="model.name", read_only=True)

    class Meta:
        model = PredictionLog
        fields = (
            "id",
            "model",
            "model_name",
            "task",
            "user",
            "user_display",
            "input_data",
            "output_data",
            "latency_ms",
            "success",
            "error_message",
            "created_at",
        )
