from rest_framework import serializers

from apps.crops.models import Crop
from apps.farms.models import Farm
from apps.yield_prediction.models import ActualYieldRecord, YieldPrediction


class YieldPredictionInputSerializer(serializers.Serializer):
    farm = serializers.PrimaryKeyRelatedField(queryset=Farm.objects.all(), required=False, allow_null=True)
    crop = serializers.PrimaryKeyRelatedField(queryset=Crop.objects.all(), required=False, allow_null=True)
    crop_name = serializers.CharField(max_length=120, required=False, allow_blank=True)
    season = serializers.CharField(max_length=60)
    state = serializers.CharField(max_length=100)
    year = serializers.IntegerField(min_value=1997, max_value=2100)
    area_hectares = serializers.FloatField(min_value=0.001, max_value=1000000)
    rainfall = serializers.FloatField(min_value=0, max_value=10000)
    temperature = serializers.FloatField(min_value=-30, max_value=60)
    humidity = serializers.FloatField(min_value=0, max_value=100)
    nitrogen = serializers.FloatField(min_value=0, max_value=1000)
    phosphorus = serializers.FloatField(min_value=0, max_value=1000)
    potassium = serializers.FloatField(min_value=0, max_value=1500)
    soil_ph = serializers.FloatField(min_value=0, max_value=14)
    fertilizer = serializers.FloatField(min_value=0, max_value=10000000)
    pesticide = serializers.FloatField(min_value=0, max_value=10000000)
    historical_yield = serializers.FloatField(min_value=0, max_value=1000, required=False, allow_null=True)

    def validate_farm(self, farm):
        request = self.context.get("request")
        if farm and request and request.user.role == "FARMER" and farm.owner.user_id != request.user.id:
            raise serializers.ValidationError("You can only use one of your own farms.")
        return farm

    def validate(self, attrs):
        if not attrs.get("crop") and not (attrs.get("crop_name") or "").strip():
            raise serializers.ValidationError({"crop_name": "Choose a crop or enter a crop name."})
        return attrs


class YieldPredictionSerializer(serializers.ModelSerializer):
    model_name = serializers.CharField(source="model.name", read_only=True)
    model_version = serializers.CharField(source="model.version", read_only=True)
    farm_name = serializers.CharField(source="farm.name", read_only=True)
    crop_display = serializers.CharField(source="crop.name", read_only=True)

    class Meta:
        model = YieldPrediction
        fields = (
            "id",
            "user",
            "farm",
            "farm_name",
            "crop",
            "crop_display",
            "model",
            "model_name",
            "model_version",
            "crop_name",
            "season",
            "state",
            "year",
            "area_hectares",
            "rainfall",
            "temperature",
            "humidity",
            "nitrogen",
            "phosphorus",
            "potassium",
            "soil_ph",
            "fertilizer",
            "pesticide",
            "historical_yield",
            "predicted_yield",
            "unit",
            "confidence_low",
            "confidence_high",
            "features_used",
            "model_metrics",
            "created_at",
        )


class ActualYieldRecordSerializer(serializers.ModelSerializer):
    farm_name = serializers.CharField(source="farm.name", read_only=True)
    crop_display = serializers.CharField(source="crop.name", read_only=True)

    class Meta:
        model = ActualYieldRecord
        fields = (
            "id",
            "user",
            "farm",
            "farm_name",
            "crop",
            "crop_display",
            "crop_name",
            "season",
            "year",
            "area_hectares",
            "actual_yield",
            "unit",
            "notes",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "user", "created_at", "updated_at")

    def validate_farm(self, farm):
        request = self.context.get("request")
        if farm and request and request.user.role == "FARMER" and farm.owner.user_id != request.user.id:
            raise serializers.ValidationError("You can only use one of your own farms.")
        return farm

    def validate(self, attrs):
        crop = attrs.get("crop")
        if crop and not attrs.get("crop_name"):
            attrs["crop_name"] = crop.name
        if not attrs.get("crop_name") and not self.instance:
            raise serializers.ValidationError({"crop_name": "Enter a crop name or select a crop."})
        return attrs
