from rest_framework.routers import DefaultRouter

from apps.disease_detection.views import DiseaseDetectionViewSet, DiseaseInfoViewSet

router = DefaultRouter()
router.register("disease-detections", DiseaseDetectionViewSet, basename="disease-detections")
router.register("disease-info", DiseaseInfoViewSet, basename="disease-info")

urlpatterns = router.urls
