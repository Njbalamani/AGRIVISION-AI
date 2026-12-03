from rest_framework.routers import DefaultRouter

from apps.irrigation.views import IrrigationRecommendationViewSet, WaterUsageViewSet

router = DefaultRouter()
router.register("irrigation-recommendations", IrrigationRecommendationViewSet, basename="irrigation-recommendations")
router.register("water-usage", WaterUsageViewSet, basename="water-usage")

urlpatterns = router.urls
