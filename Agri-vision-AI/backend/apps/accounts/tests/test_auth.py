from django.core import mail
from django.core.cache import cache
from django.test import override_settings
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import UserActivity
from apps.farmers.models import FarmerProfile
from core.testing import PASSWORD, client_for, make_user

REGISTER_PAYLOAD = {
    "username": "newfarmer",
    "email": "newfarmer@example.com",
    "password": "Str0ngPassword!",
    "password_confirm": "Str0ngPassword!",
    "first_name": "New",
    "last_name": "Farmer",
    "role": "FARMER",
    "state": "Punjab",
}


class RegistrationTests(APITestCase):
    def setUp(self):
        cache.clear()

    def test_farmer_registration_creates_profile_and_can_login(self):
        response = self.client.post("/api/auth/register/", REGISTER_PAYLOAD, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertEqual(response.data["role"], "FARMER")
        self.assertTrue(FarmerProfile.objects.filter(user__username="newfarmer").exists())
        self.assertTrue(UserActivity.objects.filter(activity_type="REGISTER").exists())

        login = self.client.post(
            "/api/auth/login/",
            {"username": "newfarmer", "password": "Str0ngPassword!"},
            format="json",
        )
        self.assertEqual(login.status_code, status.HTTP_200_OK, login.data)
        self.assertIn("access", login.data)
        self.assertIn("refresh", login.data)
        self.assertEqual(login.data["user"]["username"], "newfarmer")

    def test_registration_rejects_duplicate_email(self):
        make_user(username="existing", email="newfarmer@example.com")
        response = self.client.post("/api/auth/register/", REGISTER_PAYLOAD, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("email", response.data)

    def test_registration_rejects_weak_password(self):
        payload = {**REGISTER_PAYLOAD, "username": "weak", "email": "weak@example.com", "password": "123", "password_confirm": "123"}
        response = self.client.post("/api/auth/register/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("password", response.data)

    def test_registration_rejects_privileged_role(self):
        payload = {**REGISTER_PAYLOAD, "username": "sneaky", "email": "sneaky@example.com", "role": "SUPER_ADMIN"}
        response = self.client.post("/api/auth/register/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("role", response.data)


class LoginAndProfileTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.user = make_user(username="farmer1", role="FARMER", first_name="Farm")

    def test_login_returns_role_claim_and_user(self):
        response = self.client.post(
            "/api/auth/login/", {"username": "farmer1", "password": PASSWORD}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertEqual(response.data["user"]["role"], "FARMER")
        self.assertTrue(UserActivity.objects.filter(user=self.user, activity_type="LOGIN").exists())

    def test_login_with_bad_password_is_rejected_and_logged(self):
        response = self.client.post(
            "/api/auth/login/", {"username": "farmer1", "password": "wrong"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertTrue(UserActivity.objects.filter(activity_type="LOGIN_FAILED").exists())

    def test_profile_requires_authentication(self):
        response = self.client.get("/api/auth/profile/")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_profile_read_and_update(self):
        client = client_for(self.user)
        response = client.get("/api/auth/profile/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["username"], "farmer1")

        update = client.patch("/api/auth/profile/", {"first_name": "Updated"}, format="json")
        self.assertEqual(update.status_code, status.HTTP_200_OK, update.data)
        self.assertEqual(update.data["first_name"], "Updated")
        self.assertTrue(UserActivity.objects.filter(user=self.user, activity_type="PROFILE_UPDATE").exists())

    def test_profile_cannot_change_role(self):
        client = client_for(self.user)
        response = client.patch("/api/auth/profile/", {"role": "SUPER_ADMIN"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.user.refresh_from_db()
        self.assertEqual(self.user.role, "FARMER")


class UserAdministrationPermissionTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.farmer = make_user(username="plainfarmer", role="FARMER")
        self.admin = make_user(username="adminuser", role="AGRICULTURAL_ADMIN")

    def test_farmer_cannot_list_users(self):
        response = client_for(self.farmer).get("/api/auth/users/")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_can_list_users(self):
        response = client_for(self.admin).get("/api/auth/users/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(response.data["count"], 2)

    def test_admin_cannot_deactivate_self(self):
        response = client_for(self.admin).post(f"/api/auth/users/{self.admin.id}/toggle_active/")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class PasswordResetTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.user = make_user(username="resetme", email="resetme@example.com")

    @override_settings(DEBUG=True)
    def test_password_reset_request_and_confirm(self):
        response = self.client.post("/api/auth/password-reset/", {"email": "resetme@example.com"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("debug_reset", response.data)
        self.assertEqual(len(mail.outbox), 1)

        reset = response.data["debug_reset"]
        confirm = self.client.post(
            "/api/auth/password-reset/confirm/",
            {
                "uid": reset["uid"],
                "token": reset["token"],
                "new_password": "BrandNewPass123!",
                "new_password_confirm": "BrandNewPass123!",
            },
            format="json",
        )
        self.assertEqual(confirm.status_code, status.HTTP_200_OK, confirm.data)

        login = self.client.post(
            "/api/auth/login/", {"username": "resetme", "password": "BrandNewPass123!"}, format="json"
        )
        self.assertEqual(login.status_code, status.HTTP_200_OK)

    def test_password_reset_for_unknown_email_does_not_leak(self):
        response = self.client.post("/api/auth/password-reset/", {"email": "nobody@example.com"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(mail.outbox), 0)


class ActivityHistoryTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.user = make_user(username="activityuser", role="FARMER")

    def test_user_sees_only_own_activity(self):
        other = make_user(username="otheruser", role="FARMER")
        UserActivity.objects.create(user=self.user, activity_type="LOGIN", description="Mine")
        UserActivity.objects.create(user=other, activity_type="LOGIN", description="Theirs")

        response = client_for(self.user).get("/api/auth/activity/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        descriptions = [item["description"] for item in response.data["results"]]
        self.assertIn("Mine", descriptions)
        self.assertNotIn("Theirs", descriptions)
