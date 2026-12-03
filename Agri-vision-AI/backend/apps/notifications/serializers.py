from rest_framework import serializers

from apps.notifications.models import Notification


class NotificationSerializer(serializers.ModelSerializer):
    user_display = serializers.CharField(source="user.display_name", read_only=True)
    notification_type_display = serializers.CharField(source="get_notification_type_display", read_only=True)

    class Meta:
        model = Notification
        fields = (
            "id",
            "user",
            "user_display",
            "title",
            "message",
            "notification_type",
            "notification_type_display",
            "action_url",
            "is_read",
            "read_at",
            "metadata",
            "created_at",
        )
        read_only_fields = (
            "id",
            "user",
            "title",
            "message",
            "notification_type",
            "action_url",
            "read_at",
            "metadata",
            "created_at",
        )


class NotificationBroadcastSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=180)
    message = serializers.CharField()
    notification_type = serializers.ChoiceField(choices=Notification.NotificationType.choices, default="INFO")
    action_url = serializers.CharField(max_length=255, required=False, allow_blank=True)
    role = serializers.ChoiceField(choices=["SUPER_ADMIN", "AGRICULTURAL_ADMIN", "AGRICULTURAL_EXPERT", "FARMER", "RESEARCHER"], required=False)
    user_ids = serializers.ListField(child=serializers.IntegerField(), required=False)
