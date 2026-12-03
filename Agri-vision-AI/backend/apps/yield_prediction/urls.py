from rest_framework.routers import DefaultRouter

from apps.yield_prediction.views import ActualYieldRecordViewSet, YieldPredictionViewSet

router = DefaultRouter()
router.register("yield-predictions", YieldPredictionViewSet, basename="yield-predictions")
router.register("actual-yields", ActualYieldRecordViewSet, basename="actual-yields")

urlpatterns = router.urls
