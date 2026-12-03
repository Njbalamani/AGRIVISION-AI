from rest_framework import serializers

from apps.audit.models import AuditLog


class AuditLogSerializer(serializers.ModelSerializer):
    user_display = serializers.CharField(source="user.display_name", read_only=True)
    action_display = serializers.CharField(source="get_action_display", read_only=True)

    class Meta:
        model = AuditLog
        fields = (
            "id",
            "user",
            "user_display",
            "action",
            "action_display",
            "entity_type",
            "entity_id",
            "description",
            "ip_address",
            "user_agent",
            "method",
            "path",
            "status_code",
            "metadata",
            "created_at",
        )
