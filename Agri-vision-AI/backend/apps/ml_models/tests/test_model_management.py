from django.core.cache import cache
from django.core.management import call_command
from rest_framework import status
from rest_framework.test import APITestCase

from apps.ml_models.models import MLModel
from core.testing import client_for, make_user


class ModelManagementTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("sync_ml_models", verbosity=0)

    def setUp(self):
        cache.clear()
        self.farmer = make_user(username="mlfarmer", role="FARMER")
        self.admin = make_user(username="mladmin", role="AGRICULTURAL_ADMIN")

    def test_active_models_are_registered_for_all_tasks(self):
        tasks = set(MLModel.objects.filter(is_active=True).values_list("task", flat=True))
        self.assertEqual(tasks, {"CROP_RECOMMENDATION", "YIELD_PREDICTION", "DISEASE_DETECTION"})

    def test_authenticated_user_can_inspect_models(self):
        response = client_for(self.farmer).get("/api/ml-models/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(response.data["count"], 3)

    def test_farmer_cannot_create_models(self):
        payload = {
            "name": "Fake",
            "version": "9.9.9",
            "task": "CROP_RECOMMENDATION",
            "algorithm": "manual",
            "artifact_path": "crop_recommendation/nope.joblib",
        }
        response = client_for(self.farmer).post("/api/ml-models/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_summary_counts_active_models_and_predictions(self):
        response = client_for(self.farmer).get("/api/ml-models/summary/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(response.data["active_models"], 3)
        self.assertIn("by_task", response.data)
        self.assertIn("predictions", response.data)

    def test_admin_can_activate_model_version(self):
        model = MLModel.objects.filter(task="CROP_RECOMMENDATION", is_active=True).first()
        response = client_for(self.admin).post(f"/api/ml-models/{model.id}/activate/")
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        model.refresh_from_db()
        self.assertTrue(model.is_active)
