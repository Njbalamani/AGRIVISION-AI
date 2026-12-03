from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import permissions, viewsets
from rest_framework.decorators import action
from rest_framework.filters import OrderingFilter
from rest_framework.response import Response

from apps.notifications.models import Notification
from apps.notifications.serializers import NotificationBroadcastSerializer, NotificationSerializer
from core.permissions import IsAdministrator
from core.utils import is_privileged


class NotificationViewSet(viewsets.ModelViewSet):
    serializer_class = NotificationSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [OrderingFilter]
    ordering_fields = ["created_at", "is_read"]
    filterset_fields = ["is_read", "notification_type"]

    def get_queryset(self):
        queryset = Notification.objects.select_related("user")
        if is_privileged(self.request.user) and self.action in {"list", "retrieve", "broadcast"}:
            return queryset
        return queryset.filter(user=self.request.user)

    def get_permissions(self):
        if self.action in {"create", "destroy", "broadcast"}:
            return [permissions.IsAuthenticated(), IsAdministrator()]
        return [permissions.IsAuthenticated()]

    def perform_create(self, serializer):
        serializer.save(user=serializer.validated_data.get("user") or self.request.user)

    def perform_update(self, serializer):
        instance = serializer.save()
        if instance.is_read and not instance.read_at:
            instance.read_at = timezone.now()
            instance.save(update_fields=["read_at", "updated_at"])

    @action(detail=True, methods=["post"])
    def mark_read(self, request, pk=None):
        notification = self.get_object()
        if not notification.is_read:
            notification.is_read = True
            notification.read_at = timezone.now()
            notification.save(update_fields=["is_read", "read_at", "updated_at"])
        return Response(self.get_serializer(notification).data)

    @action(detail=False, methods=["post"])
    def mark_all_read(self, request):
        count = self.get_queryset().filter(user=request.user, is_read=False).update(
            is_read=True,
            read_at=timezone.now(),
        )
        return Response({"updated": count})

    @action(detail=False, methods=["get"])
    def unread_count(self, request):
        return Response({"unread": Notification.objects.filter(user=request.user, is_read=False).count()})

    @action(detail=False, methods=["post"])
    def broadcast(self, request):
        serializer = NotificationBroadcastSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        users = get_user_model().objects.filter(is_active=True)
        if data.get("user_ids"):
            users = users.filter(id__in=data["user_ids"])
        elif data.get("role"):
            users = users.filter(role=data["role"])
        notifications = Notification.objects.bulk_create(
            [
                Notification(
                    user=user,
                    title=data["title"],
                    message=data["message"],
                    notification_type=data["notification_type"],
                    action_url=data.get("action_url", ""),
                )
                for user in users
            ]
        )
        return Response({"created": len(notifications)}, status=201)
