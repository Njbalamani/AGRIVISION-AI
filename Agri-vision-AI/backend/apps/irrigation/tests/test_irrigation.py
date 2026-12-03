from datetime import date

from django.core.cache import cache
from rest_framework import status
from rest_framework.test import APITestCase

from core.testing import client_for, make_farm, make_farmer

IRRIGATION_PAYLOAD = {
    "soil_moisture_percent": 25.0,
    "temperature_c": 32.0,
    "rainfall_mm": 2.0,
    "crop_stage": "flowering",
}


class IrrigationApiTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.farmer, self.profile = make_farmer(username="waterfarmer")
        self.other_user, self.other_profile = make_farmer(username="waterother")
        self.farm = make_farm(self.profile, name="Water Farm", area_hectares="3.00")
        self.client = client_for(self.farmer)

    def test_recommendation_estimates_water_requirement(self):
        payload = {**IRRIGATION_PAYLOAD, "farm": self.farm.id}
        response = self.client.post("/api/irrigation-recommendations/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertGreater(response.data["net_water_requirement_mm"], 0)
        self.assertGreater(response.data["recommended_total_liters"], 0)
        self.assertIn("schedule", response.data)
        self.assertIn("not a live sensor", response.data["notes"])

    def test_high_soil_moisture_reduces_requirement(self):
        wet = {**IRRIGATION_PAYLOAD, "farm": self.farm.id, "soil_moisture_percent": 80.0}
        dry = {**IRRIGATION_PAYLOAD, "farm": self.farm.id, "soil_moisture_percent": 20.0}
        wet_response = self.client.post("/api/irrigation-recommendations/", wet, format="json")
        dry_response = self.client.post("/api/irrigation-recommendations/", dry, format="json")
        self.assertEqual(wet_response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(dry_response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(wet_response.data["net_water_requirement_mm"], 0)
        self.assertGreater(
            dry_response.data["net_water_requirement_mm"],
            wet_response.data["net_water_requirement_mm"],
        )

    def test_invalid_moisture_is_rejected(self):
        payload = {**IRRIGATION_PAYLOAD, "farm": self.farm.id, "soil_moisture_percent": 120}
        response = self.client.post("/api/irrigation-recommendations/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("soil_moisture_percent", response.data)

    def test_cannot_use_foreign_farm(self):
        foreign = make_farm(self.other_profile, name="Foreign Water Farm")
        payload = {**IRRIGATION_PAYLOAD, "farm": foreign.id}
        response = self.client.post("/api/irrigation-recommendations/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("farm", response.data)

    def test_water_usage_tracking_and_summary(self):
        payload = {
            "farm": self.farm.id,
            "usage_date": date(2024, 6, 5).isoformat(),
            "liters": 5000,
            "source": "Drip system",
        }
        response = self.client.post("/api/water-usage/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        summary = self.client.get("/api/water-usage/summary/")
        self.assertEqual(summary.status_code, status.HTTP_200_OK)
        self.assertEqual(summary.data["total_liters"], 5000)
        self.assertEqual(summary.data["records"], 1)
