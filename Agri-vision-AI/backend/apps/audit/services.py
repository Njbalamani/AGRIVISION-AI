import logging

from apps.audit.models import AuditLog
from core.utils import get_client_ip

logger = logging.getLogger(__name__)


def log_audit(
    request,
    action,
    description,
    entity_type="",
    entity_id="",
    metadata=None,
    status_code=None,
):
    try:
        user = getattr(request, "user", None)
        if not getattr(user, "is_authenticated", False):
            user = None
        return AuditLog.objects.create(
            user=user,
            action=action,
            entity_type=entity_type,
            entity_id=str(entity_id or ""),
            description=description[:500],
            ip_address=get_client_ip(request),
            user_agent=request.META.get("HTTP_USER_AGENT", "")[:400],
            method=getattr(request, "method", ""),
            path=getattr(request, "path", "")[:500],
            status_code=status_code,
            metadata=metadata or {},
        )
    except Exception:
        logger.exception("Failed to write audit log")
        return None
