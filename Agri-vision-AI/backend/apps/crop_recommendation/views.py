from django.db.models import Avg, Count
from rest_framework import mixins, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.crop_recommendation.models import CropRecommendation
from apps.crop_recommendation.serializers import CropRecommendationInputSerializer, CropRecommendationSerializer
from apps.crop_recommendation.services import recommend_crop
from core.utils import is_privileged


class CropRecommendationViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        queryset = CropRecommendation.objects.select_related("model", "farm", "user")
        if is_privileged(self.request.user):
            return queryset
        return queryset.filter(user=self.request.user)

    def get_serializer_class(self):
        if self.action == "create":
            return CropRecommendationInputSerializer
        return CropRecommendationSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        farm = serializer.validated_data.pop("farm", None)
        recommendation, model = recommend_crop(request.user, serializer.validated_data, farm=farm)
        data = CropRecommendationSerializer(recommendation).data
        data["model_details"] = {
            "name": model.name,
            "version": model.version,
            "algorithm": model.algorithm,
            "metrics": model.metrics,
        }
        return Response(data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["get"])
    def stats(self, request):
        queryset = self.get_queryset()
        return Response(
            {
                "total": queryset.count(),
                "top_crops": list(
                    queryset.values("recommended_crop")
                    .annotate(count=Count("id"))
                    .order_by("-count")[:10]
                ),
                "average_confidence": round(queryset.aggregate(value=Avg("confidence"))["value"] or 0, 4),
            }
        )
