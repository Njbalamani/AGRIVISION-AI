from rest_framework.routers import DefaultRouter

from apps.ml_models.views import MLModelViewSet, PredictionLogViewSet, TrainingRunViewSet

router = DefaultRouter()
router.register("ml-models", MLModelViewSet, basename="ml-models")
router.register("training-runs", TrainingRunViewSet, basename="training-runs")
router.register("prediction-logs", PredictionLogViewSet, basename="prediction-logs")

urlpatterns = router.urls
