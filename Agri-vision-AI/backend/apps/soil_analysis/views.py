from rest_framework import permissions, viewsets
from rest_framework.decorators import action
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.response import Response

from apps.soil_analysis.models import SoilTest
from apps.soil_analysis.serializers import SoilTestSerializer
from apps.soil_analysis.services import assess_soil, fertilizer_support
from core.permissions import IsOwnerOrPrivileged
from core.utils import is_privileged


class SoilTestViewSet(viewsets.ModelViewSet):
    serializer_class = SoilTestSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrPrivileged]
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["farm__name", "lab_name", "notes"]
    ordering_fields = ["sampled_on", "soil_ph", "created_at"]
    filterset_fields = ["farm", "source", "sampled_on"]

    def get_queryset(self):
        queryset = SoilTest.objects.select_related("farm", "farm__owner", "user")
        if is_privileged(self.request.user):
            return queryset
        return queryset.filter(user=self.request.user)

    def _apply_assessment(self, serializer):
        data = serializer.validated_data
        assessment = assess_soil(
            data.get("soil_ph", getattr(serializer.instance, "soil_ph", None)),
            data.get("nitrogen", getattr(serializer.instance, "nitrogen", None)),
            data.get("phosphorus", getattr(serializer.instance, "phosphorus", None)),
            data.get("potassium", getattr(serializer.instance, "potassium", None)),
            data.get("organic_carbon", getattr(serializer.instance, "organic_carbon", None)),
        )
        farm = data.get("farm", getattr(serializer.instance, "farm", None))
        save_kwargs = {
            "assessment": assessment,
            "fertilizer_support": fertilizer_support(assessment, farm.area_hectares if farm else 1),
        }
        if not serializer.instance:
            save_kwargs["user"] = self.request.user
        return serializer.save(**save_kwargs)

    def perform_create(self, serializer):
        self._apply_assessment(serializer)

    def perform_update(self, serializer):
        self._apply_assessment(serializer)

    @action(detail=False, methods=["get"])
    def latest(self, request):
        farm_id = request.query_params.get("farm")
        queryset = self.get_queryset()
        if farm_id:
            queryset = queryset.filter(farm_id=farm_id)
        record = queryset.order_by("-sampled_on", "-created_at").first()
        if not record:
            return Response({"detail": "No soil tests found."}, status=404)
        return Response(self.get_serializer(record).data)
