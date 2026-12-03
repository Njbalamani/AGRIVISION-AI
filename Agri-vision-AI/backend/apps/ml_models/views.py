from django.db.models import Count, Q
from rest_framework import permissions, viewsets
from rest_framework.decorators import action
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.response import Response

from apps.ml_models.models import MLModel, PredictionLog, TrainingRun
from apps.ml_models.serializers import MLModelSerializer, PredictionLogSerializer, TrainingRunSerializer
from core.permissions import IsAdministrator


class MLModelViewSet(viewsets.ModelViewSet):
    queryset = MLModel.objects.all()
    serializer_class = MLModelSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["name", "algorithm", "task", "version"]
    ordering_fields = ["created_at", "trained_at", "version", "task"]
    filterset_fields = ["task", "status", "is_active"]

    def get_permissions(self):
        if self.action in {"create", "update", "partial_update", "destroy"}:
            return [permissions.IsAuthenticated(), IsAdministrator()]
        return [permissions.IsAuthenticated()]

    @action(detail=False, methods=["get"])
    def active(self, request):
        task = request.query_params.get("task")
        queryset = MLModel.objects.filter(is_active=True, status=MLModel.Status.ACTIVE)
        if task:
            queryset = queryset.filter(task=task)
        return Response(MLModelSerializer(queryset, many=True).data)

    @action(detail=False, methods=["get"])
    def summary(self, request):
        by_task = MLModel.objects.values("task").annotate(
            models=Count("id"),
            active=Count("id", filter=Q(is_active=True)),
        )
        return Response(
            {
                "total_models": MLModel.objects.count(),
                "active_models": MLModel.objects.filter(is_active=True).count(),
                "by_task": list(by_task),
                "predictions": PredictionLog.objects.count(),
                "failed_predictions": PredictionLog.objects.filter(success=False).count(),
            }
        )

    @action(detail=True, methods=["post"])
    def activate(self, request, pk=None):
        model = self.get_object()
        MLModel.objects.filter(task=model.task, is_active=True).update(is_active=False)
        model.is_active = True
        model.status = MLModel.Status.ACTIVE
        model.save(update_fields=["is_active", "status", "updated_at"])
        return Response(MLModelSerializer(model).data)


class TrainingRunViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = TrainingRun.objects.select_related("model", "triggered_by")
    serializer_class = TrainingRunSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [OrderingFilter]
    ordering_fields = ["created_at", "status"]
    filterset_fields = ["task", "status", "model"]


class PredictionLogViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = PredictionLogSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [OrderingFilter]
    ordering_fields = ["created_at", "latency_ms", "success"]
    filterset_fields = ["task", "success", "model"]

    def get_queryset(self):
        queryset = PredictionLog.objects.select_related("model", "user")
        if self.request.user.role not in {"SUPER_ADMIN", "AGRICULTURAL_ADMIN", "AGRICULTURAL_EXPERT"}:
            queryset = queryset.filter(user=self.request.user)
        return queryset
