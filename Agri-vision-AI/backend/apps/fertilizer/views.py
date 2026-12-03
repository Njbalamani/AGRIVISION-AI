from rest_framework import mixins, permissions, status, viewsets
from rest_framework.filters import OrderingFilter
from rest_framework.response import Response

from apps.fertilizer.models import FertilizerApplication, FertilizerRecommendation
from apps.fertilizer.serializers import (
    FertilizerApplicationSerializer,
    FertilizerInputSerializer,
    FertilizerRecommendationSerializer,
)
from apps.fertilizer.services import recommend_fertilizer
from core.permissions import IsOwnerOrPrivileged
from core.utils import is_privileged


class FertilizerRecommendationViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = FertilizerRecommendationSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [OrderingFilter]
    ordering_fields = ["created_at", "area_hectares"]
    filterset_fields = ["farm", "crop", "is_lab_confirmed"]

    def get_queryset(self):
        queryset = FertilizerRecommendation.objects.select_related("farm", "crop", "soil_test", "user")
        if is_privileged(self.request.user):
            return queryset
        return queryset.filter(user=self.request.user)

    def create(self, request, *args, **kwargs):
        serializer = FertilizerInputSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data.copy()
        farm = data.pop("farm")
        crop = data.pop("crop", None)
        soil_test = data.pop("soil_test", None)
        recommendation = recommend_fertilizer(
            request.user,
            data,
            farm,
            crop=crop,
            soil_test=soil_test,
        )
        return Response(
            FertilizerRecommendationSerializer(recommendation).data,
            status=status.HTTP_201_CREATED,
        )


class FertilizerApplicationViewSet(viewsets.ModelViewSet):
    serializer_class = FertilizerApplicationSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrPrivileged]
    filter_backends = [OrderingFilter]
    ordering_fields = ["applied_on", "quantity_kg", "created_at"]
    filterset_fields = ["farm", "crop", "applied_on"]

    def get_queryset(self):
        queryset = FertilizerApplication.objects.select_related("farm", "crop", "user")
        if is_privileged(self.request.user):
            return queryset
        return queryset.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
