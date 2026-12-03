from rest_framework.routers import DefaultRouter

from apps.farmers.views import FarmerProfileViewSet

router = DefaultRouter()
router.register("farmers", FarmerProfileViewSet, basename="farmers")

urlpatterns = router.urls
