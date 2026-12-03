from datetime import date

from django.core.cache import cache
from rest_framework import status
from rest_framework.test import APITestCase

from apps.crops.models import Crop
from apps.expenses.models import Expense, Revenue
from apps.farms.models import CropHistory
from core.testing import client_for, make_farm, make_farmer, make_user


class AnalyticsDashboardTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.farmer, self.profile = make_farmer(username="dashfarmer")
        self.farm = make_farm(self.profile, name="Dashboard Farm", area_hectares="5.00")
        crop = Crop.objects.create(name="Maize", category="CEREAL")
        CropHistory.objects.create(farm=self.farm, crop=crop, season="Kharif", year=2024, area_hectares="5.00")
        Expense.objects.create(
            user=self.farmer,
            farm=self.farm,
            category="SEED",
            season="Kharif",
            expense_date=date(2024, 6, 1),
            amount="2000.00",
        )
        Revenue.objects.create(
            user=self.farmer,
            farm=self.farm,
            season="Kharif",
            revenue_date=date(2024, 10, 1),
            quantity=100,
            unit_price="30.00",
            amount="3000.00",
        )
        self.client = client_for(self.farmer)

    def test_dashboard_returns_expected_sections_for_farmer(self):
        response = self.client.get("/api/analytics/dashboard/")
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertEqual(response.data["scope"], "my farms")
        self.assertEqual(response.data["farms"]["count"], 1)
        self.assertEqual(response.data["financials"]["expenses"], 2000.0)
        self.assertEqual(response.data["financials"]["revenue"], 3000.0)
        self.assertEqual(response.data["financials"]["profit"], 1000.0)
        self.assertIn("crop_distribution", response.data)
        self.assertEqual(response.data["crop_distribution"][0]["name"], "Maize")
        self.assertIsNone(response.data["platform"]["total_users"])

    def test_admin_dashboard_is_platform_scoped(self):
        admin = make_user(username="dashadmin", role="AGRICULTURAL_ADMIN")
        response = client_for(admin).get("/api/analytics/dashboard/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["scope"], "all farms")
        self.assertIsNotNone(response.data["platform"]["total_users"])

    def test_farm_performance_endpoint(self):
        response = self.client.get("/api/analytics/farm-performance/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["profit"], 1000.0)
