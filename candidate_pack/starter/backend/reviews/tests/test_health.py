from unittest.mock import patch

from django.db import OperationalError
from django.test import override_settings
from rest_framework.test import APITestCase


class HealthEndpointTests(APITestCase):
    def test_health_ok_when_database_available(self):
        response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["status"], "ok")
        self.assertEqual(body["database"], "ok")
        self.assertIn("llm_configured", body)
        self.assertIsInstance(body["llm_configured"], bool)
        # Must not leak internals.
        self.assertNotIn("traceback", body)
        self.assertNotIn("SECRET_KEY", body)
        self.assertNotIn("DATABASE_URL", body)

    @override_settings(LLM_CONFIGURED=False)
    def test_health_reports_llm_not_configured(self):
        response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()["llm_configured"])

    @override_settings(LLM_CONFIGURED=True)
    def test_health_reports_llm_configured(self):
        response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["llm_configured"])

    @patch("reviews.views.connection.ensure_connection")
    def test_health_unavailable_when_database_connection_fails(self, ensure_connection):
        ensure_connection.side_effect = OperationalError("database unavailable")
        response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 503)
        body = response.json()
        self.assertEqual(body["status"], "unavailable")
        self.assertEqual(body["database"], "unavailable")
        self.assertNotIn("database unavailable", str(body))
