from django.contrib.auth.signals import user_logged_in, user_login_failed
from django.dispatch import receiver

from apps.accounts.models import UserActivity
from apps.audit.models import AuditLog
from core.utils import get_client_ip


@receiver(user_logged_in)
def record_login(sender, request, user, **kwargs):
    ip = get_client_ip(request) if request else None
    agent = request.META.get("HTTP_USER_AGENT", "")[:400] if request else ""
    UserActivity.objects.create(
        user=user,
        activity_type=UserActivity.ActivityType.LOGIN,
        description="User logged in",
        ip_address=ip,
        user_agent=agent,
    )
    AuditLog.objects.create(
        user=user,
        action=AuditLog.Action.LOGIN,
        entity_type="User",
        entity_id=str(user.pk),
        description=f"Login for {user.username}",
        ip_address=ip,
        user_agent=agent,
    )


@receiver(user_login_failed)
def record_failed_login(sender, credentials, request, **kwargs):
    ip = get_client_ip(request) if request else None
    agent = request.META.get("HTTP_USER_AGENT", "")[:400] if request else ""
    username = (credentials or {}).get("username") or (credentials or {}).get("email") or "unknown"
    UserActivity.objects.create(
        user=None,
        activity_type=UserActivity.ActivityType.LOGIN_FAILED,
        description=f"Failed login attempt for {username}"[:255],
        ip_address=ip,
        user_agent=agent,
        metadata={"username": str(username)[:150]},
    )
    AuditLog.objects.create(
        action=AuditLog.Action.LOGIN_FAILED,
        entity_type="User",
        description=f"Failed login attempt for {str(username)[:120]}",
        ip_address=ip,
        user_agent=agent,
    )
