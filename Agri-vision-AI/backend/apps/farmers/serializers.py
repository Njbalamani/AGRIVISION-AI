from django.contrib.auth import get_user_model
from rest_framework import serializers

from apps.farmers.models import FarmerProfile


class FarmerProfileSerializer(serializers.ModelSerializer):
    user = serializers.IntegerField(source="user_id", read_only=True)
    username = serializers.CharField(source="user.username", read_only=True)
    email = serializers.EmailField(source="user.email", read_only=True)
    farm_count = serializers.IntegerField(source="farms.count", read_only=True)
    display_name = serializers.CharField(source="user.display_name", read_only=True)

    class Meta:
        model = FarmerProfile
        fields = (
            "id",
            "user",
            "username",
            "email",
            "display_name",
            "full_name",
            "date_of_birth",
            "gender",
            "phone",
            "village",
            "district",
            "state",
            "country",
            "address",
            "experience_years",
            "primary_crop",
            "bio",
            "is_verified",
            "farm_count",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "user", "username", "email", "display_name", "is_verified", "farm_count", "created_at", "updated_at")


class FarmerProfileAdminSerializer(FarmerProfileSerializer):
    user = serializers.PrimaryKeyRelatedField(queryset=get_user_model().objects.all())
