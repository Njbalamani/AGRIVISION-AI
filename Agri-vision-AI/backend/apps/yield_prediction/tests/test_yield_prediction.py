from django.core.cache import cache
from django.core.management import call_command
from rest_framework import status
from rest_framework.test import APITestCase

from apps.yield_prediction.models import ActualYieldRecord, YieldPrediction
from core.testing import client_for, make_farm, make_farmer

YIELD_PAYLOAD = {
    "crop_name": "Rice",
    "season": "Kharif",
    "state": "Punjab",
    "year": 2021,
    "area_hectares": 2.5,
    "rainfall": 800.0,
    "temperature": 27.0,
    "humidity": 75.0,
    "nitrogen": 90.0,
    "phosphorus": 40.0,
    "potassium": 50.0,
    "soil_ph": 6.5,
    "fertilizer": 120.0,
    "pesticide": 20.0,
    "historical_yield": 3.2,
}


class YieldPredictionApiTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("sync_ml_models", verbosity=0)

    def setUp(self):
        cache.clear()
        self.farmer, self.profile = make_farmer(username="yieldfarmer")
        self.other_user, self.other_profile = make_farmer(username="yieldother")
        self.client = client_for(self.farmer)

    def test_prediction_returns_regression_output_with_interval(self):
        response = self.client.post("/api/yield-predictions/", YIELD_PAYLOAD, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertGreater(response.data["predicted_yield"], 0)
        self.assertLessEqual(response.data["confidence_low"], response.data["predicted_yield"])
        self.assertGreaterEqual(response.data["confidence_high"], response.data["predicted_yield"])
        self.assertIn("model_details", response.data)
        self.assertGreater(response.data["model_details"]["metrics"]["r2"], 0.5)
        record = YieldPrediction.objects.get(id=response.data["id"])
        self.assertEqual(record.model.task, "YIELD_PREDICTION")

    def test_prediction_works_without_explicit_historical_yield(self):
        payload = dict(YIELD_PAYLOAD)
        payload.pop("historical_yield")
        response = self.client.post("/api/yield-predictions/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertGreater(response.data["predicted_yield"], 0)

    def test_prediction_uses_prior_actual_yield_history(self):
        ActualYieldRecord.objects.create(
            user=self.farmer,
            crop_name="Rice",
            season="Kharif",
            year=2020,
            area_hectares=2.0,
            actual_yield=3.6,
        )
        payload = dict(YIELD_PAYLOAD)
        payload.pop("historical_yield")
        response = self.client.post("/api/yield-predictions/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertAlmostEqual(response.data["historical_yield"], 3.6, places=4)

    def test_prediction_requires_crop(self):
        payload = dict(YIELD_PAYLOAD)
        payload.pop("crop_name")
        response = self.client.post("/api/yield-predictions/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("crop_name", response.data)

    def test_prediction_requires_authentication(self):
        response = self.client_class().post("/api/yield-predictions/", YIELD_PAYLOAD, format="json")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_history_is_scoped_to_user(self):
        self.client.post("/api/yield-predictions/", YIELD_PAYLOAD, format="json")
        response = client_for(self.other_user).get("/api/yield-predictions/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 0)

    def test_actual_yield_record_creation(self):
        farm = make_farm(self.profile, name="Yield Farm")
        payload = {
            "farm": farm.id,
            "crop_name": "Rice",
            "season": "Kharif",
            "year": 2023,
            "area_hectares": 2.5,
            "actual_yield": 4.1,
        }
        response = self.client.post("/api/actual-yields/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertEqual(ActualYieldRecord.objects.get(id=response.data["id"]).user, self.farmer)
