from rest_framework.routers import DefaultRouter

from apps.crop_recommendation.views import CropRecommendationViewSet

router = DefaultRouter()
router.register("crop-recommendations", CropRecommendationViewSet, basename="crop-recommendations")

urlpatterns = router.urls
