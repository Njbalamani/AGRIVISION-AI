import logging

from django.contrib.auth import get_user_model
from django.utils.deprecation import MiddlewareMixin
from rest_framework_simplejwt.tokens import AccessToken

from apps.audit.models import AuditLog
from core.utils import get_client_ip

logger = logging.getLogger(__name__)
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


class AuditMiddleware(MiddlewareMixin):
    def process_response(self, request, response):
        if not request.path.startswith("/api/") or request.method in SAFE_METHODS:
            return response
        if request.path.startswith("/api/schema") or request.path.startswith("/api/docs"):
            return response
        try:
            user = getattr(request, "user", None)
            if not getattr(user, "is_authenticated", False):
                user = self._user_from_token(request)
            action = {
                "POST": AuditLog.Action.CREATE,
                "PUT": AuditLog.Action.UPDATE,
                "PATCH": AuditLog.Action.UPDATE,
                "DELETE": AuditLog.Action.DELETE,
            }.get(request.method, AuditLog.Action.ACCESS)
            AuditLog.objects.create(
                user=user,
                action=action,
                entity_type=request.path.strip("/").split("/")[-1][:120],
                description=f"{request.method} {request.path}",
                ip_address=get_client_ip(request),
                user_agent=request.META.get("HTTP_USER_AGENT", "")[:400],
                method=request.method,
                path=request.path[:500],
                status_code=getattr(response, "status_code", None),
                metadata={"query": request.GET.dict()},
            )
        except Exception:
            logger.exception("Audit middleware could not persist request log")
        return response

    @staticmethod
    def _user_from_token(request):
        header = request.META.get("HTTP_AUTHORIZATION", "")
        if not header.startswith("Bearer "):
            return None
        try:
            token = AccessToken(header.split(" ", 1)[1])
            user_id = token.get("user_id")
            if user_id:
                return get_user_model().objects.filter(pk=user_id).first()
        except Exception:
            return None
        return None
