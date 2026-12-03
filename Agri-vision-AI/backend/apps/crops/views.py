from rest_framework import permissions, viewsets
from rest_framework.filters import OrderingFilter, SearchFilter

from apps.crops.models import Crop
from apps.crops.serializers import CropSerializer
from core.permissions import IsAdministratorOrExpertOrReadOnly


class CropViewSet(viewsets.ModelViewSet):
    queryset = Crop.objects.all()
    serializer_class = CropSerializer
    permission_classes = [permissions.IsAuthenticated, IsAdministratorOrExpertOrReadOnly]
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["name", "scientific_name", "category", "season"]
    ordering_fields = ["name", "category", "created_at"]
    filterset_fields = ["category", "is_active"]
