from rest_framework.routers import DefaultRouter

from apps.weather.views import WeatherSnapshotViewSet

router = DefaultRouter()
router.register("weather-snapshots", WeatherSnapshotViewSet, basename="weather-snapshots")

urlpatterns = router.urls
