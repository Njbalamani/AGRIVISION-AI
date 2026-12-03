from rest_framework.routers import DefaultRouter

from apps.fertilizer.views import FertilizerApplicationViewSet, FertilizerRecommendationViewSet

router = DefaultRouter()
router.register("fertilizer-recommendations", FertilizerRecommendationViewSet, basename="fertilizer-recommendations")
router.register("fertilizer-applications", FertilizerApplicationViewSet, basename="fertilizer-applications")

urlpatterns = router.urls
