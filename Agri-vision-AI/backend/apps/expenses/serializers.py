from decimal import Decimal

from rest_framework import serializers

from apps.expenses.models import Expense, Revenue
from apps.farms.models import Farm


class FarmScopedSerializer(serializers.ModelSerializer):
    farm_name = serializers.CharField(source="farm.name", read_only=True)
    crop_name = serializers.CharField(source="crop.name", read_only=True)

    def validate_farm(self, farm):
        request = self.context.get("request")
        if farm and request and request.user.role == "FARMER" and farm.owner.user_id != request.user.id:
            raise serializers.ValidationError("You can only use your own farms.")
        return farm


class ExpenseSerializer(FarmScopedSerializer):
    category_display = serializers.CharField(source="get_category_display", read_only=True)

    class Meta:
        model = Expense
        fields = (
            "id",
            "user",
            "farm",
            "farm_name",
            "crop",
            "crop_name",
            "category",
            "category_display",
            "season",
            "expense_date",
            "amount",
            "description",
            "quantity",
            "unit",
            "vendor",
            "receipt",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "user", "created_at", "updated_at")


class RevenueSerializer(FarmScopedSerializer):
    amount = serializers.DecimalField(max_digits=14, decimal_places=2, required=False)

    class Meta:
        model = Revenue
        fields = (
            "id",
            "user",
            "farm",
            "farm_name",
            "crop",
            "crop_name",
            "season",
            "revenue_date",
            "quantity",
            "unit",
            "unit_price",
            "amount",
            "buyer",
            "notes",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "user", "created_at", "updated_at")

    def validate(self, attrs):
        quantity = attrs.get("quantity", getattr(self.instance, "quantity", None))
        unit_price = attrs.get("unit_price", getattr(self.instance, "unit_price", None))
        if attrs.get("amount") is None and quantity is not None and unit_price is not None:
            attrs["amount"] = Decimal(str(quantity)) * Decimal(str(unit_price))
        if attrs.get("amount") is None:
            raise serializers.ValidationError({"amount": "Provide an amount or quantity and unit price."})
        return attrs
