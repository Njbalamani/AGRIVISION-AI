from datetime import date

from django.core.cache import cache
from rest_framework import status
from rest_framework.test import APITestCase

from apps.soil_analysis.models import SoilTest
from core.testing import client_for, make_farm, make_farmer

SOIL_PAYLOAD = {
    "sampled_on": date(2024, 6, 1).isoformat(),
    "source": "SELF_REPORTED",
    "soil_ph": 6.4,
    "nitrogen": 30.0,
    "phosphorus": 15.0,
    "potassium": 25.0,
    "organic_carbon": 0.4,
}


class SoilAnalysisApiTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.farmer, self.profile = make_farmer(username="soilfarmer")
        self.other_user, self.other_profile = make_farmer(username="soilother")
        self.farm = make_farm(self.profile, name="Soil Farm")
        self.client = client_for(self.farmer)

    def test_soil_test_computes_assessment_and_deficits(self):
        payload = {**SOIL_PAYLOAD, "farm": self.farm.id}
        response = self.client.post("/api/soil-tests/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertGreater(response.data["assessment"]["overall_score"], 0)
        self.assertEqual(response.data["assessment"]["nutrients"]["nitrogen"]["status"], "low")
        self.assertIn("nutrient_deficit_units", response.data["fertilizer_support"])
        self.assertIn("disclaimer", response.data["assessment"])
        record = SoilTest.objects.get(id=response.data["id"])
        self.assertEqual(record.user, self.farmer)
        self.assertEqual(record.farm, self.farm)

    def test_lab_confirmed_source_is_retained(self):
        payload = {**SOIL_PAYLOAD, "farm": self.farm.id, "source": "LAB_CONFIRMED", "lab_name": "State Lab"}
        response = self.client.post("/api/soil-tests/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertEqual(response.data["source"], "LAB_CONFIRMED")
        self.assertEqual(response.data["source_display"], "Laboratory-confirmed")

    def test_invalid_ph_is_rejected(self):
        payload = {**SOIL_PAYLOAD, "farm": self.farm.id, "soil_ph": 15}
        response = self.client.post("/api/soil-tests/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("soil_ph", response.data)

    def test_negative_nutrient_is_rejected(self):
        payload = {**SOIL_PAYLOAD, "farm": self.farm.id, "nitrogen": -1}
        response = self.client.post("/api/soil-tests/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("nitrogen", response.data)

    def test_cannot_add_soil_test_to_foreign_farm(self):
        foreign = make_farm(self.other_profile, name="Foreign Soil Farm")
        payload = {**SOIL_PAYLOAD, "farm": foreign.id}
        response = self.client.post("/api/soil-tests/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("farm", response.data)

    def test_history_is_scoped_and_latest_works(self):
        payload = {**SOIL_PAYLOAD, "farm": self.farm.id}
        self.client.post("/api/soil-tests/", payload, format="json")
        response = self.client.get("/api/soil-tests/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)

        latest = self.client.get(f"/api/soil-tests/latest/?farm={self.farm.id}")
        self.assertEqual(latest.status_code, status.HTTP_200_OK)
        self.assertEqual(latest.data["farm"], self.farm.id)

    def test_other_farmer_cannot_view_history(self):
        SoilTest.objects.create(
            user=self.farmer,
            farm=self.farm,
            sampled_on=date(2024, 6, 1),
            soil_ph=6.5,
            nitrogen=50,
            phosphorus=30,
            potassium=40,
        )
        response = client_for(self.other_user).get("/api/soil-tests/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 0)
