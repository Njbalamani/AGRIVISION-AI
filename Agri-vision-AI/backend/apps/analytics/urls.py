from django.urls import path

from apps.analytics.views import DashboardView, FarmPerformanceView

urlpatterns = [
    path("analytics/dashboard/", DashboardView.as_view(), name="analytics-dashboard"),
    path("analytics/farm-performance/", FarmPerformanceView.as_view(), name="analytics-farm-performance"),
]
