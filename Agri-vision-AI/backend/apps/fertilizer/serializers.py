from rest_framework import serializers

from apps.crops.models import Crop
from apps.farms.models import Farm
from apps.fertilizer.models import FertilizerApplication, FertilizerRecommendation
from apps.soil_analysis.models import SoilTest


class FertilizerInputSerializer(serializers.Serializer):
    farm = serializers.PrimaryKeyRelatedField(queryset=Farm.objects.all())
    crop = serializers.PrimaryKeyRelatedField(queryset=Crop.objects.all(), required=False, allow_null=True)
    soil_test = serializers.PrimaryKeyRelatedField(queryset=SoilTest.objects.all(), required=False, allow_null=True)
    nitrogen = serializers.FloatField(min_value=0, max_value=1000, required=False)
    phosphorus = serializers.FloatField(min_value=0, max_value=1000, required=False)
    potassium = serializers.FloatField(min_value=0, max_value=1500, required=False)
    soil_ph = serializers.FloatField(min_value=0, max_value=14, required=False)
    organic_carbon = serializers.FloatField(min_value=0, max_value=100, required=False)
    area_hectares = serializers.FloatField(min_value=0.001, max_value=1000000, required=False)

    def validate_farm(self, farm):
        request = self.context.get("request")
        if request and request.user.role == "FARMER" and farm.owner.user_id != request.user.id:
            raise serializers.ValidationError("You can only use your own farms.")
        return farm

    def validate(self, attrs):
        farm = attrs["farm"]
        soil_test = attrs.get("soil_test")
        if soil_test and soil_test.farm_id != farm.id:
            raise serializers.ValidationError({"soil_test": "The soil test must belong to the selected farm."})
        if not soil_test:
            soil_test = SoilTest.objects.filter(farm=farm).order_by("-sampled_on").first()
            if soil_test:
                attrs["soil_test"] = soil_test
        for field in ("nitrogen", "phosphorus", "potassium", "soil_ph"):
            if attrs.get(field) is None and soil_test:
                attrs[field] = getattr(soil_test, field)
            if attrs.get(field) is None:
                raise serializers.ValidationError({field: "Provide a value or attach a soil test for this farm."})
        if attrs.get("organic_carbon") is None and soil_test:
            attrs["organic_carbon"] = soil_test.organic_carbon
        if attrs.get("area_hectares") is None:
            attrs["area_hectares"] = farm.area_hectares
        return attrs


class FertilizerRecommendationSerializer(serializers.ModelSerializer):
    farm_name = serializers.CharField(source="farm.name", read_only=True)
    crop_name = serializers.CharField(source="crop.name", read_only=True)

    class Meta:
        model = FertilizerRecommendation
        fields = (
            "id",
            "user",
            "farm",
            "farm_name",
            "crop",
            "crop_name",
            "soil_test",
            "nitrogen",
            "phosphorus",
            "potassium",
            "soil_ph",
            "area_hectares",
            "deficiencies",
            "recommendations",
            "estimated_quantities",
            "disclaimer",
            "is_lab_confirmed",
            "created_at",
        )


class FertilizerApplicationSerializer(serializers.ModelSerializer):
    farm_name = serializers.CharField(source="farm.name", read_only=True)
    crop_name = serializers.CharField(source="crop.name", read_only=True)

    class Meta:
        model = FertilizerApplication
        fields = (
            "id",
            "user",
            "farm",
            "farm_name",
            "crop",
            "crop_name",
            "product_name",
            "quantity_kg",
            "applied_on",
            "notes",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "user", "created_at", "updated_at")

    def validate_farm(self, farm):
        request = self.context.get("request")
        if request and request.user.role == "FARMER" and farm.owner.user_id != request.user.id:
            raise serializers.ValidationError("You can only record applications for your own farms.")
        return farm
