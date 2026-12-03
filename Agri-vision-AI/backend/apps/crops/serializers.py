from rest_framework import serializers

from apps.crops.models import Crop


class CropSerializer(serializers.ModelSerializer):
    category_display = serializers.CharField(source="get_category_display", read_only=True)

    class Meta:
        model = Crop
        fields = "__all__"
        read_only_fields = ("id", "created_at", "updated_at", "category_display")
