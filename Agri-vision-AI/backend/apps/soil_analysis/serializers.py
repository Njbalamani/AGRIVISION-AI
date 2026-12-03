from rest_framework import serializers

from apps.farms.models import Farm
from apps.soil_analysis.models import SoilTest


class SoilTestSerializer(serializers.ModelSerializer):
    farm_name = serializers.CharField(source="farm.name", read_only=True)
    user_display = serializers.CharField(source="user.display_name", read_only=True)
    source_display = serializers.CharField(source="get_source_display", read_only=True)

    class Meta:
        model = SoilTest
        fields = (
            "id",
            "user",
            "user_display",
            "farm",
            "farm_name",
            "sampled_on",
            "source",
            "source_display",
            "lab_name",
            "report_file",
            "soil_ph",
            "nitrogen",
            "phosphorus",
            "potassium",
            "organic_carbon",
            "moisture_percent",
            "electrical_conductivity",
            "assessment",
            "fertilizer_support",
            "notes",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "user", "assessment", "fertilizer_support", "created_at", "updated_at")

    def validate_farm(self, farm):
        request = self.context.get("request")
        if farm and request and request.user.role == "FARMER" and farm.owner.user_id != request.user.id:
            raise serializers.ValidationError("You can only add soil tests to your own farms.")
        return farm

    def validate_soil_ph(self, value):
        if not 0 <= value <= 14:
            raise serializers.ValidationError("Soil pH must be between 0 and 14.")
        return value

    def validate(self, attrs):
        for field in ("nitrogen", "phosphorus", "potassium"):
            value = attrs.get(field, getattr(self.instance, field, None))
            if value is not None and value < 0:
                raise serializers.ValidationError({field: "Nutrient values cannot be negative."})
        return attrs
