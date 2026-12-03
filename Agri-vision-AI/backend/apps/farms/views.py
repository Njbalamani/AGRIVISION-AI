from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.response import Response

from apps.farms.models import CropHistory, Farm
from apps.farms.serializers import CropHistorySerializer, FarmSerializer
from core.permissions import IsAdministratorOrFarmer
from core.utils import is_privileged


class FarmViewSet(viewsets.ModelViewSet):
    serializer_class = FarmSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["name", "location_name", "soil_type", "irrigation_type", "owner__full_name"]
    ordering_fields = ["name", "area_hectares", "created_at"]
    filterset_fields = ["soil_type", "irrigation_type", "is_active"]

    def get_queryset(self):
        queryset = Farm.objects.select_related("owner", "owner__user").prefetch_related("crop_history")
        if is_privileged(self.request.user):
            return queryset
        if self.request.user.role == "FARMER":
            return queryset.filter(owner__user=self.request.user)
        return queryset.none()

    def perform_create(self, serializer):
        if self.request.user.role == "FARMER":
            profile = self.request.user.farmer_profile
            serializer.save(owner=profile)
            return
        if self.request.user.role not in {"SUPER_ADMIN", "AGRICULTURAL_ADMIN"}:
            from rest_framework.exceptions import PermissionDenied

            raise PermissionDenied("Only administrators or farmers can create farms.")
        owner = serializer.validated_data.get("owner")
        if not owner:
            from rest_framework.exceptions import ValidationError

            raise ValidationError({"owner": "Choose a farmer profile for this farm."})
        serializer.save(owner=owner)

    def perform_update(self, serializer):
        if self.request.user.role == "FARMER":
            serializer.save(owner=self.request.user.farmer_profile)
            return
        serializer.save()

    def get_permissions(self):
        if self.action in {"create", "destroy", "update", "partial_update"}:
            return [permissions.IsAuthenticated(), IsAdministratorOrFarmer()]
        return [permissions.IsAuthenticated()]

    @action(detail=True, methods=["get"])
    def dashboard(self, request, pk=None):
        farm = self.get_object()
        soil_tests = farm.soil_tests.order_by("-sampled_on")[:5]
        recent_expenses = farm.expenses.order_by("-expense_date")[:5]
        recent_revenue = farm.revenues.order_by("-revenue_date")[:5]
        return Response(
            {
                "farm": FarmSerializer(farm).data,
                "crop_history": CropHistorySerializer(farm.crop_history.select_related("crop"), many=True).data,
                "soil_tests": [
                    {
                        "id": item.id,
                        "sampled_on": item.sampled_on,
                        "soil_ph": item.soil_ph,
                        "nitrogen": item.nitrogen,
                        "phosphorus": item.phosphorus,
                        "potassium": item.potassium,
                        "source": item.source,
                        "source_label": item.get_source_display(),
                    }
                    for item in soil_tests
                ],
                "expenses": [
                    {"id": item.id, "category": item.category, "amount": str(item.amount), "expense_date": item.expense_date}
                    for item in recent_expenses
                ],
                "revenue": [
                    {"id": item.id, "amount": str(item.amount), "revenue_date": item.revenue_date}
                    for item in recent_revenue
                ],
            }
        )


class CropHistoryViewSet(viewsets.ModelViewSet):
    serializer_class = CropHistorySerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [OrderingFilter]
    ordering_fields = ["year", "created_at", "area_hectares"]
    filterset_fields = ["farm", "crop", "season", "year"]

    def get_queryset(self):
        queryset = CropHistory.objects.select_related("farm", "farm__owner__user", "crop")
        if is_privileged(self.request.user):
            return queryset
        return queryset.filter(farm__owner__user=self.request.user)

    def perform_create(self, serializer):
        farm = serializer.validated_data.get("farm")
        if self.request.user.role == "FARMER" and farm.owner.user != self.request.user:
            from rest_framework.exceptions import PermissionDenied

            raise PermissionDenied("You can only add crop history to your own farms.")
        serializer.save()

    def get_permissions(self):
        if self.action in {"create", "destroy", "update", "partial_update"}:
            return [permissions.IsAuthenticated(), IsAdministratorOrFarmer()]
        return [permissions.IsAuthenticated()]
