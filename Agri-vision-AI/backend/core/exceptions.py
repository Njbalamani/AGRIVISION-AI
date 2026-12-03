import logging

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler

logger = logging.getLogger(__name__)


class ModelUnavailableError(Exception):
    pass


class ExternalServiceError(Exception):
    pass


def api_exception_handler(exc, context):
    if isinstance(exc, ModelUnavailableError):
        return Response(
            {
                "detail": str(exc),
                "code": "model_unavailable",
                "hint": "Run the documented training pipeline and sync model metadata before using this endpoint.",
            },
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    if isinstance(exc, ExternalServiceError):
        return Response(
            {"detail": str(exc), "code": "external_service_unavailable"},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    response = exception_handler(exc, context)
    if response is not None:
        return response
    logger.exception("Unhandled API exception", exc_info=exc)
    return Response(
        {"detail": "An unexpected server error occurred.", "code": "server_error"},
        status=status.HTTP_500_INTERNAL_SERVER_ERROR,
    )
