from rest_framework import serializers

from apps.crops.models import Crop
from apps.farms.models import CropHistory, Farm
from apps.farmers.models import FarmerProfile


class FarmSerializer(serializers.ModelSerializer):
    owner = serializers.PrimaryKeyRelatedField(
        queryset=FarmerProfile.objects.select_related("user"),
        required=False,
    )
    owner_name = serializers.CharField(source="owner.full_name", read_only=True)
    owner_email = serializers.EmailField(source="owner.user.email", read_only=True)
    soil_type_display = serializers.CharField(source="get_soil_type_display", read_only=True)
    irrigation_type_display = serializers.CharField(source="get_irrigation_type_display", read_only=True)
    crop_count = serializers.IntegerField(source="crop_history.count", read_only=True)

    class Meta:
        model = Farm
        fields = (
            "id",
            "owner",
            "owner_name",
            "owner_email",
            "name",
            "location_name",
            "latitude",
            "longitude",
            "area_hectares",
            "soil_type",
            "soil_type_display",
            "irrigation_type",
            "irrigation_type_display",
            "water_source",
            "ownership_type",
            "established_date",
            "is_active",
            "notes",
            "crop_count",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "owner_name", "owner_email", "crop_count", "created_at", "updated_at")

    def validate_area_hectares(self, value):
        if value <= 0:
            raise serializers.ValidationError("Area must be greater than zero.")
        return value


class CropHistorySerializer(serializers.ModelSerializer):
    crop_name = serializers.CharField(source="crop.name", read_only=True)
    farm_name = serializers.CharField(source="farm.name", read_only=True)
    crop_category = serializers.CharField(source="crop.category", read_only=True)

    class Meta:
        model = CropHistory
        fields = (
            "id",
            "farm",
            "farm_name",
            "crop",
            "crop_name",
            "crop_category",
            "season",
            "year",
            "area_hectares",
            "yield_amount",
            "production_amount",
            "notes",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "crop_name", "farm_name", "crop_category", "created_at", "updated_at")

    def validate(self, attrs):
        farm = attrs.get("farm") or getattr(self.instance, "farm", None)
        crop = attrs.get("crop") or getattr(self.instance, "crop", None)
        if farm and crop and crop.category == Crop.Category.OTHER:
            pass
        return attrs
