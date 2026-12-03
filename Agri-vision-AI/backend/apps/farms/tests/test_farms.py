from django.core.cache import cache
from rest_framework import status
from rest_framework.test import APITestCase

from apps.crops.models import Crop
from apps.farms.models import CropHistory, Farm
from core.testing import client_for, make_farm, make_farmer, make_user

FARM_PAYLOAD = {
    "name": "North Field",
    "location_name": "Village Green",
    "area_hectares": "4.25",
    "soil_type": "BLACK",
    "irrigation_type": "DRIP",
    "latitude": "21.145800",
    "longitude": "79.088200",
}


class FarmCreationTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.farmer, self.profile = make_farmer(username="farmowner")
        self.other_user, self.other_profile = make_farmer(username="otherfarmer")

    def test_farmer_creates_farm_owned_automatically(self):
        response = client_for(self.farmer).post("/api/farms/", FARM_PAYLOAD, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        farm = Farm.objects.get(id=response.data["id"])
        self.assertEqual(farm.owner, self.profile)
        self.assertEqual(farm.name, "North Field")

    def test_farmer_sees_only_own_farms(self):
        make_farm(self.profile, name="Mine")
        make_farm(self.other_profile, name="Theirs")
        response = client_for(self.farmer).get("/api/farms/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        names = [item["name"] for item in response.data["results"]]
        self.assertEqual(names, ["Mine"])

    def test_farm_area_must_be_positive(self):
        payload = {**FARM_PAYLOAD, "area_hectares": "0"}
        response = client_for(self.farmer).post("/api/farms/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("area_hectares", response.data)

    def test_researcher_cannot_create_farm(self):
        researcher = make_user(username="farmresearcher", role="RESEARCHER")
        response = client_for(researcher).post("/api/farms/", FARM_PAYLOAD, format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_must_choose_owner(self):
        admin = make_user(username="farmadmin", role="AGRICULTURAL_ADMIN")
        response = client_for(admin).post("/api/farms/", FARM_PAYLOAD, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("owner", response.data)

    def test_admin_can_create_farm_for_farmer(self):
        admin = make_user(username="farmadmin2", role="AGRICULTURAL_ADMIN")
        payload = {**FARM_PAYLOAD, "owner": self.profile.id}
        response = client_for(admin).post("/api/farms/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertEqual(Farm.objects.get(id=response.data["id"]).owner, self.profile)

    def test_farm_dashboard_returns_related_data(self):
        farm = make_farm(self.profile, name="Dashboard Farm")
        crop = Crop.objects.create(name="Rice", category="CEREAL")
        CropHistory.objects.create(farm=farm, crop=crop, season="Kharif", year=2024, area_hectares="2.00")
        response = client_for(self.farmer).get(f"/api/farms/{farm.id}/dashboard/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["farm"]["name"], "Dashboard Farm")
        self.assertEqual(len(response.data["crop_history"]), 1)

    def test_crop_history_requires_own_farm(self):
        farm = make_farm(self.profile, name="Own Farm")
        crop = Crop.objects.create(name="Wheat", category="CEREAL")
        payload = {"farm": farm.id, "crop": crop.id, "season": "Rabi", "year": 2024, "area_hectares": "1.50"}
        response = client_for(self.farmer).post("/api/crop-history/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)

        other_farm = make_farm(self.other_profile, name="Other Farm")
        payload["farm"] = other_farm.id
        response = client_for(self.farmer).post("/api/crop-history/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
