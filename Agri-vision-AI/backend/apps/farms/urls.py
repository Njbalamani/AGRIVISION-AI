from rest_framework.routers import DefaultRouter

from apps.farms.views import CropHistoryViewSet, FarmViewSet

router = DefaultRouter()
router.register("farms", FarmViewSet, basename="farms")
router.register("crop-history", CropHistoryViewSet, basename="crop-history")

urlpatterns = router.urls
