from django.core.cache import cache
from rest_framework import status
from rest_framework.test import APITestCase

from core.testing import client_for, make_farmer, make_user


class FarmerProfileTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.user, self.profile = make_farmer(username="farmer_a")
        self.other_user, self.other_profile = make_farmer(username="farmer_b")

    def test_farmer_can_read_own_profile(self):
        response = client_for(self.user).get("/api/farmers/me/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["id"], self.profile.id)
        self.assertEqual(response.data["username"], "farmer_a")

    def test_farmer_only_sees_own_profile_in_list(self):
        response = client_for(self.user).get("/api/farmers/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        ids = [item["id"] for item in response.data["results"]]
        self.assertEqual(ids, [self.profile.id])

    def test_farmer_can_update_own_profile(self):
        response = client_for(self.user).patch(
            f"/api/farmers/{self.profile.id}/", {"village": "Green Village"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertEqual(response.data["village"], "Green Village")

    def test_farmer_cannot_delete_profile(self):
        response = client_for(self.user).delete(f"/api/farmers/{self.profile.id}/")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_sees_all_farmer_profiles(self):
        admin = make_user(username="farmadmin", role="AGRICULTURAL_ADMIN")
        response = client_for(admin).get("/api/farmers/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(response.data["count"], 2)

    def test_researcher_does_not_receive_farmer_profile_list(self):
        researcher = make_user(username="researcher1", role="RESEARCHER")
        response = client_for(researcher).get("/api/farmers/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 0)
