from django.db.models import Avg, Count
from rest_framework import mixins, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.response import Response

from apps.yield_prediction.models import ActualYieldRecord, YieldPrediction
from apps.yield_prediction.serializers import (
    ActualYieldRecordSerializer,
    YieldPredictionInputSerializer,
    YieldPredictionSerializer,
)
from apps.yield_prediction.services import predict_yield
from core.permissions import IsOwnerOrPrivileged
from core.utils import is_privileged


class YieldPredictionViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["crop_name", "season", "state"]
    ordering_fields = ["created_at", "year", "predicted_yield"]
    filterset_fields = ["crop_name", "season", "state", "year", "farm"]

    def get_queryset(self):
        queryset = YieldPrediction.objects.select_related("model", "farm", "crop", "user")
        if is_privileged(self.request.user):
            return queryset
        return queryset.filter(user=self.request.user)

    def get_serializer_class(self):
        if self.action == "create":
            return YieldPredictionInputSerializer
        return YieldPredictionSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data.copy()
        farm = data.pop("farm", None)
        crop = data.pop("crop", None)
        prediction, model = predict_yield(request.user, data, farm=farm, crop=crop)
        data = YieldPredictionSerializer(prediction).data
        data["model_details"] = {
            "name": model.name,
            "version": model.version,
            "algorithm": model.algorithm,
            "metrics": {
                key: model.metrics.get(key)
                for key in ("r2", "mae", "rmse", "mape_percent", "train_rows", "test_rows")
                if key in model.metrics
            },
        }
        return Response(data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["get"])
    def stats(self, request):
        queryset = self.get_queryset()
        return Response(
            {
                "total": queryset.count(),
                "average_predicted_yield": round(
                    queryset.aggregate(value=Avg("predicted_yield"))["value"] or 0,
                    4,
                ),
                "by_crop": list(
                    queryset.values("crop_name")
                    .annotate(count=Count("id"), average_yield=Avg("predicted_yield"))
                    .order_by("-count")[:10]
                ),
            }
        )


class ActualYieldRecordViewSet(viewsets.ModelViewSet):
    serializer_class = ActualYieldRecordSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrPrivileged]
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["crop_name", "season", "notes"]
    ordering_fields = ["year", "actual_yield", "created_at"]
    filterset_fields = ["crop_name", "season", "year", "farm", "crop"]

    def get_queryset(self):
        queryset = ActualYieldRecord.objects.select_related("farm", "crop", "user")
        if is_privileged(self.request.user):
            return queryset
        return queryset.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
