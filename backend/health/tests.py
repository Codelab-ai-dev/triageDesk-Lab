from unittest.mock import patch

from django.db import OperationalError, connection
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient


class HealthViewTests(SimpleTestCase):
    def setUp(self) -> None:
        self.client = APIClient()
        self.url = reverse("health:health")

    def test_get_returns_ok(self) -> None:
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_only_get_is_allowed(self) -> None:
        with self.assertLogs("django.request", level="WARNING"):
            response = self.client.post(self.url, {}, format="json")

        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    def test_unknown_host_is_rejected(self) -> None:
        with self.assertLogs("django.security.DisallowedHost", level="ERROR"):
            response = self.client.get(self.url, HTTP_HOST="evil.example.com")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_security_headers_are_set(self) -> None:
        response = self.client.get(self.url)

        self.assertEqual(response["X-Content-Type-Options"], "nosniff")
        self.assertEqual(response["X-Frame-Options"], "DENY")
        self.assertEqual(response["Referrer-Policy"], "same-origin")


class ReadinessViewTests(TestCase):
    def setUp(self) -> None:
        self.client = APIClient()
        self.url = reverse("health:ready")

    def test_returns_ok_when_database_answers(self) -> None:
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_returns_503_without_details_when_database_fails(self) -> None:
        with (
            patch.object(connection, "cursor", side_effect=OperationalError("password=secret")),
            self.assertLogs("health.views", level="ERROR"),
            self.assertLogs("django.request", level="ERROR"),
        ):
            response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)
        self.assertEqual(response.json(), {"status": "unavailable"})
        self.assertNotIn("secret", response.content.decode())
