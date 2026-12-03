from rest_framework.routers import DefaultRouter

from apps.crops.views import CropViewSet

router = DefaultRouter()
router.register("crops", CropViewSet, basename="crops")

urlpatterns = router.urls
