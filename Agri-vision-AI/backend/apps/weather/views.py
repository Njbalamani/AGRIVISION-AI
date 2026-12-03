from rest_framework import mixins, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.filters import OrderingFilter
from rest_framework.response import Response

from apps.weather.models import WeatherSnapshot
from apps.weather.serializers import WeatherRefreshSerializer, WeatherSnapshotSerializer
from apps.weather.services import fetch_weather
from core.utils import is_privileged


class WeatherSnapshotViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = WeatherSnapshotSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [OrderingFilter]
    ordering_fields = ["fetched_at", "created_at"]
    filterset_fields = ["farm", "is_sample_data"]

    def get_queryset(self):
        queryset = WeatherSnapshot.objects.select_related("farm", "user")
        if is_privileged(self.request.user):
            return queryset
        return queryset.filter(user=self.request.user)

    @action(detail=False, methods=["post"])
    def refresh(self, request):
        serializer = WeatherRefreshSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        snapshot = fetch_weather(request.user, serializer.validated_data["farm"])
        return Response(WeatherSnapshotSerializer(snapshot).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["get"])
    def latest(self, request):
        farm = request.query_params.get("farm")
        if not farm:
            return Response({"farm": ["This query parameter is required."]}, status=400)
        snapshot = self.get_queryset().filter(farm_id=farm).order_by("-fetched_at").first()
        if not snapshot:
            return Response({"detail": "No weather snapshot exists for this farm."}, status=404)
        return Response(self.get_serializer(snapshot).data)
