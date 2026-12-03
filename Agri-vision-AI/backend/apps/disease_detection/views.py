from django.db.models import Avg, Count
from rest_framework import mixins, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.response import Response

from apps.disease_detection.models import DiseaseDetection, DiseaseInfo
from apps.disease_detection.serializers import (
    DiseaseDetectionInputSerializer,
    DiseaseDetectionSerializer,
    DiseaseInfoSerializer,
)
from apps.disease_detection.services import detect_disease
from core.permissions import IsAdminOrExpert
from core.utils import is_privileged


class DiseaseDetectionViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["crop_name", "disease_name", "predicted_label"]
    ordering_fields = ["created_at", "confidence", "disease_name"]
    filterset_fields = ["is_healthy", "status", "crop_name", "farm"]

    def get_queryset(self):
        queryset = DiseaseDetection.objects.select_related("model", "farm", "crop", "user")
        if is_privileged(self.request.user):
            return queryset
        return queryset.filter(user=self.request.user)

    def get_serializer_class(self):
        if self.action == "create":
            return DiseaseDetectionInputSerializer
        return DiseaseDetectionSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data.copy()
        image = data.pop("image")
        farm = data.pop("farm", None)
        crop = data.pop("crop", None)
        detection, model = detect_disease(request.user, image, farm=farm, crop=crop)
        data = DiseaseDetectionSerializer(detection, context={"request": request}).data
        data["model_details"] = {
            "name": model.name,
            "version": model.version,
            "algorithm": model.algorithm,
            "metrics": {
                key: model.metrics.get(key)
                for key in ("selected_model", "test_accuracy", "test_loss")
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
                "healthy": queryset.filter(is_healthy=True).count(),
                "diseased": queryset.filter(is_healthy=False).count(),
                "average_confidence": round(queryset.aggregate(value=Avg("confidence"))["value"] or 0, 4),
                "top_diseases": list(
                    queryset.exclude(disease_name="")
                    .values("disease_name")
                    .annotate(count=Count("id"))
                    .order_by("-count")[:10]
                ),
            }
        )


class DiseaseInfoViewSet(viewsets.ModelViewSet):
    queryset = DiseaseInfo.objects.all()
    serializer_class = DiseaseInfoSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["label", "crop_name", "disease_name", "symptoms"]
    ordering_fields = ["crop_name", "disease_name", "severity", "created_at"]
    filterset_fields = ["crop_name", "is_healthy", "severity"]

    def get_permissions(self):
        if self.action in {"create", "update", "partial_update", "destroy"}:
            return [permissions.IsAuthenticated(), IsAdminOrExpert()]
        return [permissions.IsAuthenticated()]
