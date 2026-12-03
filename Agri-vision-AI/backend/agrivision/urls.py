from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularRedocView, SpectacularSwaggerView

from core.views import health_check

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/health/", health_check, name="health-check"),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
    path("api/auth/", include("apps.accounts.urls")),
    path("api/", include("apps.farmers.urls")),
    path("api/", include("apps.farms.urls")),
    path("api/", include("apps.crops.urls")),
    path("api/", include("apps.crop_recommendation.urls")),
    path("api/", include("apps.disease_detection.urls")),
    path("api/", include("apps.yield_prediction.urls")),
    path("api/", include("apps.soil_analysis.urls")),
    path("api/", include("apps.weather.urls")),
    path("api/", include("apps.irrigation.urls")),
    path("api/", include("apps.fertilizer.urls")),
    path("api/", include("apps.expenses.urls")),
    path("api/", include("apps.analytics.urls")),
    path("api/", include("apps.ml_models.urls")),
    path("api/", include("apps.notifications.urls")),
    path("api/", include("apps.audit.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
