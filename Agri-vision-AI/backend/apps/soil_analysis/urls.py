from rest_framework.routers import DefaultRouter

from apps.soil_analysis.views import SoilTestViewSet

router = DefaultRouter()
router.register("soil-tests", SoilTestViewSet, basename="soil-tests")

urlpatterns = router.urls
