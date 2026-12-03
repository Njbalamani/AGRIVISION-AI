from django.core.cache import cache
from django.core.management import call_command
from rest_framework import status
from rest_framework.test import APITestCase

from apps.crop_recommendation.models import CropRecommendation
from core.testing import client_for, make_farm, make_farmer

RECOMMENDATION_PAYLOAD = {
    "nitrogen": 90,
    "phosphorus": 42,
    "potassium": 43,
    "temperature": 25.5,
    "humidity": 82.0,
    "soil_ph": 6.5,
    "rainfall": 210.0,
}


class CropRecommendationApiTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("sync_ml_models", verbosity=0)

    def setUp(self):
        cache.clear()
        self.farmer, self.profile = make_farmer(username="recfarmer")
        self.other_user, self.other_profile = make_farmer(username="recother")
        self.client = client_for(self.farmer)

    def test_prediction_returns_real_model_output(self):
        response = self.client.post("/api/crop-recommendations/", RECOMMENDATION_PAYLOAD, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertTrue(response.data["recommended_crop"])
        self.assertGreater(response.data["confidence"], 0)
        self.assertLessEqual(response.data["confidence"], 1)
        self.assertEqual(len(response.data["top_predictions"]), 5)
        self.assertIn("model_details", response.data)
        self.assertGreater(response.data["model_details"]["metrics"]["accuracy"], 0.5)
        record = CropRecommendation.objects.get(id=response.data["id"])
        self.assertEqual(record.model.task, "CROP_RECOMMENDATION")
        self.assertTrue(record.explanation)

    def test_prediction_rejects_out_of_range_input(self):
        payload = {**RECOMMENDATION_PAYLOAD, "soil_ph": 15}
        response = self.client.post("/api/crop-recommendations/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("soil_ph", response.data)

    def test_prediction_requires_all_features(self):
        payload = dict(RECOMMENDATION_PAYLOAD)
        payload.pop("rainfall")
        response = self.client.post("/api/crop-recommendations/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("rainfall", response.data)

    def test_prediction_requires_authentication(self):
        response = self.client_class().post("/api/crop-recommendations/", RECOMMENDATION_PAYLOAD, format="json")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_farmer_only_sees_own_recommendations(self):
        self.client.post("/api/crop-recommendations/", RECOMMENDATION_PAYLOAD, format="json")
        response = client_for(self.other_user).get("/api/crop-recommendations/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 0)

    def test_farmer_cannot_attach_another_farmers_farm(self):
        foreign_farm = make_farm(self.other_profile, name="Foreign")
        payload = {**RECOMMENDATION_PAYLOAD, "farm": foreign_farm.id}
        response = self.client.post("/api/crop-recommendations/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("farm", response.data)

    def test_stats_endpoint(self):
        self.client.post("/api/crop-recommendations/", RECOMMENDATION_PAYLOAD, format="json")
        response = self.client.get("/api/crop-recommendations/stats/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["total"], 1)
        self.assertTrue(response.data["top_crops"])
