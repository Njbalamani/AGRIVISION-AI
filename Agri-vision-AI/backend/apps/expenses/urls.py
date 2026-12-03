from rest_framework.routers import DefaultRouter

from apps.expenses.views import ExpenseViewSet, RevenueViewSet

router = DefaultRouter()
router.register("expenses", ExpenseViewSet, basename="expenses")
router.register("revenues", RevenueViewSet, basename="revenues")

urlpatterns = router.urls
