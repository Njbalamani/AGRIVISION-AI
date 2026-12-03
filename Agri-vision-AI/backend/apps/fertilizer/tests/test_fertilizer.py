from datetime import date

from django.core.cache import cache
from rest_framework import status
from rest_framework.test import APITestCase

from apps.soil_analysis.models import SoilTest
from core.testing import client_for, make_farm, make_farmer


class FertilizerApiTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.farmer, self.profile = make_farmer(username="fertfarmer")
        self.other_user, self.other_profile = make_farmer(username="fertother")
        self.farm = make_farm(self.profile, name="Fertilizer Farm", area_hectares="2.00")
        self.client = client_for(self.farmer)

    def _soil_test(self, source="SELF_REPORTED"):
        return SoilTest.objects.create(
            user=self.farmer,
            farm=self.farm,
            sampled_on=date(2024, 6, 1),
            source=source,
            soil_ph=6.2,
            nitrogen=25,
            phosphorus=10,
            potassium=20,
            organic_carbon=0.3,
            assessment={},
            fertilizer_support={},
        )

    def test_recommendation_from_soil_test_flags_deficiencies(self):
        soil = self._soil_test()
        response = self.client.post(
            "/api/fertilizer-recommendations/", {"farm": self.farm.id, "soil_test": soil.id}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertFalse(response.data["is_lab_confirmed"])
        self.assertIn("deficiencies", response.data)
        self.assertIn("estimated_quantities", response.data)
        self.assertIn("decision-support", response.data["disclaimer"])

    def test_lab_confirmed_soil_test_sets_flag(self):
        soil = self._soil_test(source="LAB_CONFIRMED")
        response = self.client.post(
            "/api/fertilizer-recommendations/", {"farm": self.farm.id, "soil_test": soil.id}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertTrue(response.data["is_lab_confirmed"])

    def test_recommendation_requires_nutrients_or_soil_test(self):
        response = self.client.post(
            "/api/fertilizer-recommendations/", {"farm": self.farm.id}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_inline_nutrients_are_accepted(self):
        payload = {
            "farm": self.farm.id,
            "nitrogen": 20,
            "phosphorus": 15,
            "potassium": 30,
            "soil_ph": 6.5,
        }
        response = self.client.post("/api/fertilizer-recommendations/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)

    def test_cannot_use_foreign_farm(self):
        foreign = make_farm(self.other_profile, name="Foreign Fertilizer Farm")
        payload = {
            "farm": foreign.id,
            "nitrogen": 20,
            "phosphorus": 15,
            "potassium": 30,
            "soil_ph": 6.5,
        }
        response = self.client.post("/api/fertilizer-recommendations/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("farm", response.data)

    def test_application_history(self):
        payload = {
            "farm": self.farm.id,
            "product_name": "NPK 10-10-10",
            "quantity_kg": 50,
            "applied_on": date(2024, 6, 10).isoformat(),
        }
        response = self.client.post("/api/fertilizer-applications/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        listed = self.client.get("/api/fertilizer-applications/")
        self.assertEqual(listed.status_code, status.HTTP_200_OK)
        self.assertEqual(listed.data["count"], 1)
