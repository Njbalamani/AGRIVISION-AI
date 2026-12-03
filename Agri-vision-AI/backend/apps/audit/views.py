from rest_framework import permissions, viewsets
from rest_framework.filters import OrderingFilter, SearchFilter

from apps.audit.models import AuditLog
from apps.audit.serializers import AuditLogSerializer
from core.permissions import IsAdministrator


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = AuditLogSerializer
    permission_classes = [permissions.IsAuthenticated, IsAdministrator]
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["description", "entity_type", "user__username", "path"]
    ordering_fields = ["created_at", "action", "status_code"]
    filterset_fields = ["action", "method", "status_code"]

    def get_queryset(self):
        return AuditLog.objects.select_related("user")
