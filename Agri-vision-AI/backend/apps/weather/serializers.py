from rest_framework import serializers

from apps.farms.models import Farm
from apps.weather.models import WeatherSnapshot


class WeatherRefreshSerializer(serializers.Serializer):
    farm = serializers.PrimaryKeyRelatedField(queryset=Farm.objects.all())

    def validate_farm(self, farm):
        request = self.context.get("request")
        if request and request.user.role == "FARMER" and farm.owner.user_id != request.user.id:
            raise serializers.ValidationError("You can only request weather for your own farms.")
        return farm


class WeatherSnapshotSerializer(serializers.ModelSerializer):
    farm_name = serializers.CharField(source="farm.name", read_only=True)
    data_status = serializers.SerializerMethodField()

    class Meta:
        model = WeatherSnapshot
        fields = (
            "id",
            "user",
            "farm",
            "farm_name",
            "source",
            "is_sample_data",
            "data_status",
            "temperature_c",
            "humidity_percent",
            "rainfall_mm",
            "wind_speed_ms",
            "condition",
            "forecast",
            "alerts",
            "insights",
            "fetched_at",
            "created_at",
        )

    def get_data_status(self, obj):
        return "Sample data" if obj.is_sample_data else "Live provider data"
