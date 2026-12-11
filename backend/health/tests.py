from django.test import SimpleTestCase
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
