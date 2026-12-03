import io
import shutil
import tempfile

import numpy as np
from django.core.cache import cache
from django.core.management import call_command
from django.test import override_settings
from PIL import Image
from rest_framework import status
from rest_framework.test import APITestCase

from apps.disease_detection.models import DiseaseDetection, DiseaseInfo
from core.testing import client_for, make_farmer, make_user

TEST_MEDIA_ROOT = tempfile.mkdtemp(prefix="agrivision_test_media_")


def make_leaf_image(size=128):
    array = np.zeros((size, size, 3), dtype=np.uint8)
    green = np.random.default_rng(42).integers(50, 220, size=(size, size), dtype=np.uint8)
    array[:, :, 0] = green // 3
    array[:, :, 1] = green
    array[:, :, 2] = green // 4
    buffer = io.BytesIO()
    Image.fromarray(array).save(buffer, format="PNG")
    buffer.seek(0)
    return buffer


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class DiseaseDetectionApiTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("sync_ml_models", verbosity=0)

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEST_MEDIA_ROOT, ignore_errors=True)

    def setUp(self):
        cache.clear()
        self.farmer, self.profile = make_farmer(username="leafscan")
        self.other_user, self.other_profile = make_farmer(username="leafscan2")
        self.client = client_for(self.farmer)

    def test_detection_returns_real_prediction(self):
        from django.core.files.uploadedfile import SimpleUploadedFile

        upload = SimpleUploadedFile("leaf.png", make_leaf_image().read(), content_type="image/png")
        response = self.client.post("/api/disease-detections/", {"image": upload}, format="multipart")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertTrue(response.data["predicted_label"])
        self.assertGreater(response.data["confidence"], 0)
        self.assertLessEqual(response.data["confidence"], 1)
        self.assertEqual(len(response.data["top_predictions"]), 5)
        self.assertIn("model_details", response.data)
        self.assertTrue(DiseaseDetection.objects.filter(id=response.data["id"]).exists())

    def test_detection_rejects_non_image_upload(self):
        from django.core.files.uploadedfile import SimpleUploadedFile

        upload = SimpleUploadedFile("notes.txt", b"not an image", content_type="text/plain")
        response = self.client.post("/api/disease-detections/", {"image": upload}, format="multipart")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("image", response.data)

    def test_detection_rejects_too_small_image(self):
        from django.core.files.uploadedfile import SimpleUploadedFile

        upload = SimpleUploadedFile("tiny.png", make_leaf_image(32).read(), content_type="image/png")
        response = self.client.post("/api/disease-detections/", {"image": upload}, format="multipart")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("64x64", str(response.data))

    def test_detection_requires_authentication(self):
        from django.core.files.uploadedfile import SimpleUploadedFile

        upload = SimpleUploadedFile("leaf.png", make_leaf_image().read(), content_type="image/png")
        response = self.client_class().post("/api/disease-detections/", {"image": upload}, format="multipart")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_history_is_scoped_to_user(self):
        DiseaseDetection.objects.create(user=self.farmer, status="COMPLETED", predicted_label="Tomato_healthy")
        DiseaseDetection.objects.create(user=self.other_user, status="COMPLETED", predicted_label="Potato_healthy")
        response = self.client.get("/api/disease-detections/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)

    def test_farmer_cannot_manage_disease_library(self):
        payload = {"label": "Test___disease", "crop_name": "Test", "disease_name": "Disease"}
        response = self.client.post("/api/disease-info/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_can_manage_disease_library(self):
        admin = make_user(username="diseaseadmin", role="AGRICULTURAL_ADMIN")
        payload = {
            "label": "Test___disease",
            "crop_name": "Test",
            "disease_name": "Disease",
            "is_healthy": False,
            "severity": "LOW",
        }
        response = client_for(admin).post("/api/disease-info/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertTrue(DiseaseInfo.objects.filter(label="Test___disease").exists())
