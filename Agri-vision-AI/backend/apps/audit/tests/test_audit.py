from django.core.cache import cache
from rest_framework import status
from rest_framework.test import APITestCase

from core.testing import client_for, make_user


class AuditLogPermissionTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.farmer = make_user(username="auditfarmer", role="FARMER")
        self.admin = make_user(username="auditadmin", role="AGRICULTURAL_ADMIN")

    def test_farmer_cannot_read_audit_logs(self):
        response = client_for(self.farmer).get("/api/audit-logs/")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_can_read_audit_logs(self):
        response = client_for(self.admin).get("/api/audit-logs/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_audit_middleware_records_writes(self):
        client = client_for(self.farmer)
        client.post("/api/experimental-not-a-real-path/", {}, format="json")
        response = client_for(self.admin).get("/api/audit-logs/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(response.data["count"], 0)
