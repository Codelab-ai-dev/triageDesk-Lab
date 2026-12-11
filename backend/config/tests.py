import os
from unittest.mock import patch

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.db import connection
from django.test import SimpleTestCase

from config.settings import env_int, env_secret, env_str


class DatabaseSettingsTests(SimpleTestCase):
    def test_uses_postgresql_only(self) -> None:
        self.assertEqual(list(settings.DATABASES), ["default"])
        self.assertEqual(settings.DATABASES["default"]["ENGINE"], "django.db.backends.postgresql")
        self.assertEqual(connection.vendor, "postgresql")

    def test_host_resolves_through_docker_dns(self) -> None:
        self.assertEqual(settings.DATABASES["default"]["HOST"], "db")


class EnvHelperTests(SimpleTestCase):
    def test_env_str_rejects_missing_value(self) -> None:
        with patch.dict(os.environ, {}, clear=True), self.assertRaises(ImproperlyConfigured):
            env_str("POSTGRES_PASSWORD")

    def test_env_str_rejects_blank_value(self) -> None:
        with (
            patch.dict(os.environ, {"POSTGRES_PASSWORD": "  "}),
            self.assertRaises(ImproperlyConfigured),
        ):
            env_str("POSTGRES_PASSWORD")

    def test_env_int_parses_and_defaults(self) -> None:
        with patch.dict(os.environ, {"N": "30"}):
            self.assertEqual(env_int("N", default=60), 30)
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(env_int("N", default=60), 60)

    def test_env_int_rejects_garbage(self) -> None:
        with patch.dict(os.environ, {"N": "abc"}), self.assertRaises(ImproperlyConfigured):
            env_int("N", default=60)


class ApiTokenSettingTests(SimpleTestCase):
    def test_api_token_is_loaded_from_settings(self) -> None:
        self.assertGreaterEqual(len(settings.API_TOKEN), 32)

    def test_env_secret_rejects_missing_value(self) -> None:
        with patch.dict(os.environ, {}, clear=True), self.assertRaises(ImproperlyConfigured):
            env_secret("DJANGO_API_TOKEN")

    def test_env_secret_rejects_short_value(self) -> None:
        with (
            patch.dict(os.environ, {"DJANGO_API_TOKEN": "change-me"}),
            self.assertRaises(ImproperlyConfigured),
        ):
            env_secret("DJANGO_API_TOKEN")

    def test_env_secret_accepts_long_value(self) -> None:
        token = "x" * 32
        with patch.dict(os.environ, {"DJANGO_API_TOKEN": token}):
            self.assertEqual(env_secret("DJANGO_API_TOKEN"), token)
