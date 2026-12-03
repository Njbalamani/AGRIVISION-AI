from rest_framework import mixins, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.filters import OrderingFilter
from rest_framework.response import Response

from apps.irrigation.models import IrrigationRecommendation, WaterUsage
from apps.irrigation.serializers import (
    IrrigationInputSerializer,
    IrrigationRecommendationSerializer,
    WaterUsageSerializer,
)
from apps.irrigation.services import recommend_irrigation
from core.permissions import IsOwnerOrPrivileged
from core.utils import is_privileged


class IrrigationRecommendationViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = IrrigationRecommendationSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [OrderingFilter]
    ordering_fields = ["created_at", "net_water_requirement_mm", "recommended_total_liters"]
    filterset_fields = ["farm", "crop", "frequency_days"]

    def get_queryset(self):
        queryset = IrrigationRecommendation.objects.select_related("farm", "crop", "user")
        if is_privileged(self.request.user):
            return queryset
        return queryset.filter(user=self.request.user)

    def create(self, request, *args, **kwargs):
        serializer = IrrigationInputSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data.copy()
        farm = data.pop("farm")
        crop = data.pop("crop", None)
        recommendation = recommend_irrigation(request.user, data, farm=farm, crop=crop)
        return Response(
            IrrigationRecommendationSerializer(recommendation).data,
            status=status.HTTP_201_CREATED,
        )


class WaterUsageViewSet(viewsets.ModelViewSet):
    serializer_class = WaterUsageSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrPrivileged]
    filter_backends = [OrderingFilter]
    ordering_fields = ["usage_date", "liters", "created_at"]
    filterset_fields = ["farm", "usage_date"]

    def get_queryset(self):
        queryset = WaterUsage.objects.select_related("farm", "user")
        if is_privileged(self.request.user):
            return queryset
        return queryset.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    @action(detail=False, methods=["get"])
    def summary(self, request):
        queryset = self.get_queryset()
        total = sum(queryset.values_list("liters", flat=True))
        return Response({"total_liters": round(total, 2), "records": queryset.count()})
