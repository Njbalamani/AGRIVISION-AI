from rest_framework import serializers

from apps.crops.models import Crop
from apps.disease_detection.models import DiseaseDetection, DiseaseInfo
from apps.farms.models import Farm


class DiseaseDetectionInputSerializer(serializers.Serializer):
    image = serializers.ImageField()
    farm = serializers.PrimaryKeyRelatedField(queryset=Farm.objects.all(), required=False, allow_null=True)
    crop = serializers.PrimaryKeyRelatedField(queryset=Crop.objects.all(), required=False, allow_null=True)

    def validate_farm(self, farm):
        request = self.context.get("request")
        if farm and request and request.user.role == "FARMER" and farm.owner.user_id != request.user.id:
            raise serializers.ValidationError("You can only use one of your own farms.")
        return farm


class DiseaseInfoSerializer(serializers.ModelSerializer):
    severity_display = serializers.CharField(source="get_severity_display", read_only=True)

    class Meta:
        model = DiseaseInfo
        fields = (
            "id",
            "label",
            "crop_name",
            "disease_name",
            "is_healthy",
            "description",
            "symptoms",
            "prevention",
            "treatment",
            "severity",
            "severity_display",
            "source_reference",
            "created_at",
            "updated_at",
        )


class DiseaseDetectionSerializer(serializers.ModelSerializer):
    model_name = serializers.CharField(source="model.name", read_only=True)
    model_version = serializers.CharField(source="model.version", read_only=True)
    farm_name = serializers.CharField(source="farm.name", read_only=True)
    crop_name_display = serializers.CharField(source="crop.name", read_only=True)
    image_url = serializers.SerializerMethodField()
    confidence_percent = serializers.SerializerMethodField()

    class Meta:
        model = DiseaseDetection
        fields = (
            "id",
            "user",
            "farm",
            "farm_name",
            "crop",
            "crop_name_display",
            "model",
            "model_name",
            "model_version",
            "image",
            "image_url",
            "status",
            "predicted_label",
            "crop_name",
            "disease_name",
            "confidence",
            "confidence_percent",
            "is_healthy",
            "top_predictions",
            "recommendations",
            "error_message",
            "completed_at",
            "created_at",
        )

    def get_image_url(self, obj):
        request = self.context.get("request")
        if not obj.image:
            return None
        return request.build_absolute_uri(obj.image.url) if request else obj.image.url

    def get_confidence_percent(self, obj):
        return round((obj.confidence or 0) * 100, 2)
