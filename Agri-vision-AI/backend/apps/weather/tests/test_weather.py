from django.core.cache import cache
from rest_framework import status
from rest_framework.test import APITestCase

from apps.weather.models import WeatherSnapshot
from core.testing import client_for, make_farm, make_farmer


class WeatherApiTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.farmer, self.profile = make_farmer(username="weatherfarmer")
        self.other_user, self.other_profile = make_farmer(username="weatherother")
        self.farm = make_farm(self.profile, name="Weather Farm")
        self.client = client_for(self.farmer)

    def test_refresh_creates_clearly_labelled_sample_snapshot(self):
        response = self.client.post("/api/weather-snapshots/refresh/", {"farm": self.farm.id}, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertTrue(response.data["is_sample_data"])
        self.assertEqual(response.data["data_status"], "Sample data")
        self.assertEqual(len(response.data["forecast"]), 7)
        self.assertIn("insights", response.data)
        self.assertTrue(WeatherSnapshot.objects.filter(farm=self.farm).exists())

    def test_refresh_rejects_foreign_farm(self):
        foreign = make_farm(self.other_profile, name="Foreign Weather Farm")
        response = self.client.post("/api/weather-snapshots/refresh/", {"farm": foreign.id}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("farm", response.data)

    def test_latest_requires_farm_parameter(self):
        response = self.client.get("/api/weather-snapshots/latest/")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_latest_returns_snapshot_after_refresh(self):
        self.client.post("/api/weather-snapshots/refresh/", {"farm": self.farm.id}, format="json")
        response = self.client.get(f"/api/weather-snapshots/latest/?farm={self.farm.id}")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["farm"], self.farm.id)

    def test_history_is_scoped_to_user(self):
        self.client.post("/api/weather-snapshots/refresh/", {"farm": self.farm.id}, format="json")
        response = client_for(self.other_user).get("/api/weather-snapshots/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 0)
