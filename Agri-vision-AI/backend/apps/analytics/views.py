from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db.models import Avg, Count, F, Q, Sum
from django.db.models.functions import TruncMonth
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.crop_recommendation.models import CropRecommendation
from apps.disease_detection.models import DiseaseDetection
from apps.expenses.models import Expense, Revenue
from apps.farms.models import CropHistory, Farm
from apps.irrigation.models import IrrigationRecommendation
from apps.notifications.models import Notification
from apps.soil_analysis.models import SoilTest
from apps.weather.models import WeatherSnapshot
from apps.yield_prediction.models import YieldPrediction
from core.utils import is_privileged


def visible_farms(user):
    queryset = Farm.objects.select_related("owner", "owner__user")
    if is_privileged(user):
        return queryset
    return queryset.filter(owner__user=user)


def scoped(queryset, user):
    if is_privileged(user):
        return queryset
    return queryset.filter(Q(user=user) | Q(farm__owner__user=user))


class DashboardView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        farms = visible_farms(request.user)
        farm_ids = list(farms.values_list("id", flat=True))
        expenses = Expense.objects.filter(farm_id__in=farm_ids)
        revenues = Revenue.objects.filter(farm_id__in=farm_ids)
        expense_total = expenses.aggregate(value=Sum("amount"))["value"] or Decimal("0")
        revenue_total = revenues.aggregate(value=Sum("amount"))["value"] or Decimal("0")
        disease = scoped(DiseaseDetection.objects.all(), request.user)
        yields = scoped(YieldPrediction.objects.all(), request.user)
        recommendations = scoped(CropRecommendation.objects.all(), request.user)
        expense_months = {
            str(item["month"])[:7]: float(item["total"])
            for item in expenses.annotate(month=TruncMonth("expense_date")).values("month").annotate(total=Sum("amount")).order_by("month")
        }
        revenue_months = {
            str(item["month"])[:7]: float(item["total"])
            for item in revenues.annotate(month=TruncMonth("revenue_date")).values("month").annotate(total=Sum("amount")).order_by("month")
        }
        month_keys = sorted(set(expense_months) | set(revenue_months))
        recent_detections = disease.select_related("farm").order_by("-created_at")[:5]
        recent_yields = yields.select_related("farm").order_by("-created_at")[:5]
        recent_recommendations = recommendations.order_by("-created_at")[:5]
        return Response(
            {
                "scope": "all farms" if is_privileged(request.user) else "my farms",
                "farms": {
                    "count": farms.count(),
                    "total_area_hectares": round(float(farms.aggregate(value=Sum("area_hectares"))["value"] or 0), 2),
                },
                "financials": {
                    "expenses": float(expense_total),
                    "revenue": float(revenue_total),
                    "profit": float(revenue_total - expense_total),
                    "monthly": [
                        {
                            "month": key,
                            "expenses": expense_months.get(key, 0),
                            "revenue": revenue_months.get(key, 0),
                        }
                        for key in month_keys
                    ],
                },
                "activity": {
                    "crop_recommendations": recommendations.count(),
                    "disease_detections": disease.count(),
                    "diseased_leaf_detections": disease.filter(is_healthy=False).count(),
                    "yield_predictions": yields.count(),
                    "soil_tests": SoilTest.objects.filter(farm_id__in=farm_ids).count(),
                    "weather_snapshots": WeatherSnapshot.objects.filter(farm_id__in=farm_ids).count(),
                    "irrigation_plans": IrrigationRecommendation.objects.filter(farm_id__in=farm_ids).count(),
                    "unread_notifications": Notification.objects.filter(user=request.user, is_read=False).count(),
                },
                "averages": {
                    "yield_prediction": round(float(yields.aggregate(value=Avg("predicted_yield"))["value"] or 0), 4),
                    "leaf_confidence": round(float(disease.aggregate(value=Avg("confidence"))["value"] or 0), 4),
                },
                "crop_distribution": list(
                    CropHistory.objects.filter(farm__in=farms)
                    .values(name=F("crop__name"))
                    .annotate(count=Count("id"))
                    .order_by("-count")[:10]
                ),
                "disease_distribution": list(
                    disease.exclude(disease_name="")
                    .values("disease_name")
                    .annotate(count=Count("id"))
                    .order_by("-count")[:10]
                ),
                "recent": {
                    "disease_detections": [
                        {
                            "id": item.id,
                            "crop_name": item.crop_name,
                            "disease_name": item.disease_name,
                            "confidence": item.confidence,
                            "is_healthy": item.is_healthy,
                            "created_at": item.created_at,
                        }
                        for item in recent_detections
                    ],
                    "yield_predictions": [
                        {
                            "id": item.id,
                            "crop_name": item.crop_name,
                            "year": item.year,
                            "predicted_yield": item.predicted_yield,
                            "unit": item.unit,
                            "created_at": item.created_at,
                        }
                        for item in recent_yields
                    ],
                    "crop_recommendations": [
                        {
                            "id": item.id,
                            "recommended_crop": item.recommended_crop,
                            "confidence": item.confidence,
                            "created_at": item.created_at,
                        }
                        for item in recent_recommendations
                    ],
                },
                "platform": {
                    "total_users": get_user_model().objects.count() if is_privileged(request.user) else None,
                },
            }
        )


class FarmPerformanceView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        farms = visible_farms(request.user)
        results = []
        for farm in farms:
            expense_total = farm.expenses.aggregate(value=Sum("amount"))["value"] or Decimal("0")
            revenue_total = farm.revenues.aggregate(value=Sum("amount"))["value"] or Decimal("0")
            results.append(
                {
                    "farm_id": farm.id,
                    "farm_name": farm.name,
                    "area_hectares": farm.area_hectares,
                    "expenses": float(expense_total),
                    "revenue": float(revenue_total),
                    "profit": float(revenue_total - expense_total),
                    "average_predicted_yield": round(
                        float(farm.yield_predictions.aggregate(value=Avg("predicted_yield"))["value"] or 0),
                        4,
                    ),
                    "disease_detections": farm.disease_detections.count(),
                    "soil_tests": farm.soil_tests.count(),
                }
            )
        results.sort(key=lambda item: item["profit"], reverse=True)
        return Response({"count": len(results), "results": results})
