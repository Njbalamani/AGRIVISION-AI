from rest_framework import serializers

from apps.crop_recommendation.models import CropRecommendation
from apps.farms.models import Farm


class CropRecommendationInputSerializer(serializers.Serializer):
    farm = serializers.PrimaryKeyRelatedField(queryset=Farm.objects.all(), required=False, allow_null=True)
    nitrogen = serializers.FloatField(min_value=0, max_value=300)
    phosphorus = serializers.FloatField(min_value=0, max_value=300)
    potassium = serializers.FloatField(min_value=0, max_value=400)
    temperature = serializers.FloatField(min_value=-20, max_value=60)
    humidity = serializers.FloatField(min_value=0, max_value=100)
    soil_ph = serializers.FloatField(min_value=0, max_value=14)
    rainfall = serializers.FloatField(min_value=0, max_value=5000)

    def validate_farm(self, farm):
        request = self.context.get("request")
        if farm and request and request.user.role == "FARMER" and farm.owner.user_id != request.user.id:
            raise serializers.ValidationError("You can only use one of your own farms.")
        return farm


class CropRecommendationSerializer(serializers.ModelSerializer):
    model_name = serializers.CharField(source="model.name", read_only=True)
    model_version = serializers.CharField(source="model.version", read_only=True)
    farm_name = serializers.CharField(source="farm.name", read_only=True)
    confidence_percent = serializers.SerializerMethodField()

    class Meta:
        model = CropRecommendation
        fields = (
            "id",
            "user",
            "farm",
            "farm_name",
            "model",
            "model_name",
            "model_version",
            "nitrogen",
            "phosphorus",
            "potassium",
            "temperature",
            "humidity",
            "soil_ph",
            "rainfall",
            "recommended_crop",
            "confidence",
            "confidence_percent",
            "top_predictions",
            "input_factors",
            "explanation",
            "created_at",
        )

    def get_confidence_percent(self, obj):
        return round(obj.confidence * 100, 2)
