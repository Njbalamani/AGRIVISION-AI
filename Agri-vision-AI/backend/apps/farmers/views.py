from rest_framework import permissions, viewsets
from rest_framework.decorators import action
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.response import Response

from apps.farmers.models import FarmerProfile
from apps.farmers.serializers import FarmerProfileAdminSerializer, FarmerProfileSerializer
from core.permissions import IsAdminOrExpert, IsAdministrator, IsOwnerOrPrivileged


class FarmerProfileViewSet(viewsets.ModelViewSet):
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["full_name", "district", "state", "primary_crop", "user__email"]
    ordering_fields = ["full_name", "created_at", "district", "state"]

    def get_queryset(self):
        queryset = FarmerProfile.objects.select_related("user").prefetch_related("farms")
        if self.request.user.role in {"SUPER_ADMIN", "AGRICULTURAL_ADMIN", "AGRICULTURAL_EXPERT"}:
            return queryset
        return queryset.filter(user=self.request.user)

    def get_serializer_class(self):
        if self.request.user.role in {"SUPER_ADMIN", "AGRICULTURAL_ADMIN"}:
            return FarmerProfileAdminSerializer
        return FarmerProfileSerializer

    def get_permissions(self):
        if self.action in {"create", "destroy"}:
            return [permissions.IsAuthenticated(), IsAdministrator()]
        if self.action in {"update", "partial_update"}:
            return [permissions.IsAuthenticated(), IsOwnerOrPrivileged()]
        if self.action in {"list", "retrieve", "me"}:
            return [permissions.IsAuthenticated()]
        return [permissions.IsAuthenticated(), IsAdminOrExpert()]

    @action(detail=False, methods=["get"])
    def me(self, request):
        profile = FarmerProfile.objects.select_related("user").filter(user=request.user).first()
        if not profile:
            return Response({"detail": "No farmer profile exists for this account."}, status=404)
        return Response(FarmerProfileSerializer(profile).data)
