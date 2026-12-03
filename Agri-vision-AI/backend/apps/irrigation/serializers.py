from rest_framework import serializers

from apps.crops.models import Crop
from apps.farms.models import Farm
from apps.irrigation.models import IrrigationRecommendation, WaterUsage


class IrrigationInputSerializer(serializers.Serializer):
    farm = serializers.PrimaryKeyRelatedField(queryset=Farm.objects.all())
    crop = serializers.PrimaryKeyRelatedField(queryset=Crop.objects.all(), required=False, allow_null=True)
    crop_stage = serializers.CharField(max_length=60, required=False, allow_blank=True)
    soil_moisture_percent = serializers.FloatField(min_value=0, max_value=100)
    temperature_c = serializers.FloatField(min_value=-30, max_value=60)
    rainfall_mm = serializers.FloatField(min_value=0, max_value=1000)
    area_hectares = serializers.FloatField(min_value=0.001, max_value=1000000, required=False)
    reference_et0_mm_day = serializers.FloatField(min_value=0.1, max_value=20, required=False)
    crop_coefficient = serializers.FloatField(min_value=0.1, max_value=2.0, required=False)

    def validate_farm(self, farm):
        request = self.context.get("request")
        if request and request.user.role == "FARMER" and farm.owner.user_id != request.user.id:
            raise serializers.ValidationError("You can only use your own farms.")
        return farm


class IrrigationRecommendationSerializer(serializers.ModelSerializer):
    farm_name = serializers.CharField(source="farm.name", read_only=True)
    crop_name = serializers.CharField(source="crop.name", read_only=True)

    class Meta:
        model = IrrigationRecommendation
        fields = (
            "id",
            "user",
            "farm",
            "farm_name",
            "crop",
            "crop_name",
            "crop_stage",
            "soil_moisture_percent",
            "temperature_c",
            "rainfall_mm",
            "area_hectares",
            "reference_et0_mm_day",
            "crop_coefficient",
            "net_water_requirement_mm",
            "recommended_total_liters",
            "recommended_liters_per_hectare",
            "frequency_days",
            "schedule",
            "water_usage_liters",
            "notes",
            "created_at",
        )


class WaterUsageSerializer(serializers.ModelSerializer):
    farm_name = serializers.CharField(source="farm.name", read_only=True)

    class Meta:
        model = WaterUsage
        fields = (
            "id",
            "farm",
            "farm_name",
            "user",
            "usage_date",
            "liters",
            "source",
            "notes",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "user", "created_at", "updated_at")

    def validate_farm(self, farm):
        request = self.context.get("request")
        if request and request.user.role == "FARMER" and farm.owner.user_id != request.user.id:
            raise serializers.ValidationError("You can only record water use for your own farms.")
        return farm
