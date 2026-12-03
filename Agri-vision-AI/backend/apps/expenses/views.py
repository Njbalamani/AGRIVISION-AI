from decimal import Decimal

from django.db.models import Sum
from django.db.models.functions import TruncMonth
from rest_framework import permissions, viewsets
from rest_framework.decorators import action
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.response import Response

from apps.expenses.models import Expense, Revenue
from apps.expenses.serializers import ExpenseSerializer, RevenueSerializer
from core.permissions import IsOwnerOrPrivileged
from core.utils import is_privileged


class ExpenseViewSet(viewsets.ModelViewSet):
    serializer_class = ExpenseSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrPrivileged]
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["description", "vendor", "season"]
    ordering_fields = ["expense_date", "amount", "created_at"]
    filterset_fields = ["farm", "crop", "category", "season", "expense_date"]

    def get_queryset(self):
        queryset = Expense.objects.select_related("farm", "crop", "user")
        if is_privileged(self.request.user):
            return queryset
        return queryset.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    @action(detail=False, methods=["get"])
    def summary(self, request):
        expenses = self.get_queryset()
        revenues = Revenue.objects.select_related("farm", "crop", "user")
        if not is_privileged(request.user):
            revenues = revenues.filter(user=request.user)
        filters = {}
        for key in ("farm", "season"):
            if request.query_params.get(key):
                filters[key] = request.query_params[key]
        if filters:
            expenses = expenses.filter(**filters)
            revenues = revenues.filter(**filters)
        expense_total = expenses.aggregate(value=Sum("amount"))["value"] or Decimal("0")
        revenue_total = revenues.aggregate(value=Sum("amount"))["value"] or Decimal("0")
        expense_months = {
            str(item["month"])[:7]: item["total"]
            for item in expenses.annotate(month=TruncMonth("expense_date")).values("month").annotate(total=Sum("amount")).order_by("month")
        }
        revenue_months = {
            str(item["month"])[:7]: item["total"]
            for item in revenues.annotate(month=TruncMonth("revenue_date")).values("month").annotate(total=Sum("amount")).order_by("month")
        }
        month_keys = sorted(set(expense_months) | set(revenue_months))
        return Response(
            {
                "expense_total": expense_total,
                "revenue_total": revenue_total,
                "profit": revenue_total - expense_total,
                "by_category": list(expenses.values("category").annotate(total=Sum("amount")).order_by("-total")),
                "monthly": [
                    {
                        "month": key,
                        "expenses": expense_months.get(key, 0),
                        "revenue": revenue_months.get(key, 0),
                    }
                    for key in month_keys
                ],
            }
        )


class RevenueViewSet(viewsets.ModelViewSet):
    serializer_class = RevenueSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrPrivileged]
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["buyer", "season", "notes"]
    ordering_fields = ["revenue_date", "amount", "created_at"]
    filterset_fields = ["farm", "crop", "season", "revenue_date"]

    def get_queryset(self):
        queryset = Revenue.objects.select_related("farm", "crop", "user")
        if is_privileged(self.request.user):
            return queryset
        return queryset.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
