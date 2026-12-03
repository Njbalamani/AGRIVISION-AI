from django.db import connection
from django.http import JsonResponse
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response


@api_view(["GET"])
@permission_classes([AllowAny])
def health_check(request):
    database_ok = True
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except Exception:
        database_ok = False
    status_code = 200 if database_ok else 503
    return JsonResponse(
        {"status": "ok" if database_ok else "degraded", "database": database_ok},
        status=status_code,
    )


def api_root(request):
    return Response(
        {
            "name": "AgriVision AI API",
            "docs": "/api/docs/",
            "health": "/api/health/",
        }
    )
