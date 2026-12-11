from typing import Any

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings

from tickets.models import Ticket
from tickets.serializers import DESCRIPTION_MAX_LENGTH

User = get_user_model()

TOKEN = "test-token-not-the-real-one"
LIST_URL = "/api/tickets/"


def detail_url(pk: int) -> str:
    return f"/api/tickets/{pk}/"


@override_settings(API_TOKEN=TOKEN)
class ApiTestCase(TestCase):
    """Base class: the token is overridden so tests never depend on the env."""

    def setUp(self) -> None:
        self.agent = User.objects.create_user(username="agent", password=None)
        self.client.defaults["HTTP_AUTHORIZATION"] = f"Bearer {TOKEN}"

    def post(self, payload: dict[str, Any]) -> Any:
        return self.client.post(LIST_URL, payload, content_type="application/json")

    def put(self, pk: int, payload: dict[str, Any]) -> Any:
        return self.client.put(detail_url(pk), payload, content_type="application/json")

    def patch(self, pk: int, payload: dict[str, Any]) -> Any:
        return self.client.patch(detail_url(pk), payload, content_type="application/json")


class AuthenticationTests(ApiTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.ticket = Ticket.objects.create(title="Existing")
        del self.client.defaults["HTTP_AUTHORIZATION"]

    def test_missing_token_is_401_with_challenge(self) -> None:
        response = self.client.get(LIST_URL)

        self.assertEqual(response.status_code, 401)
        self.assertEqual(response["WWW-Authenticate"], "Bearer")

    def test_wrong_token_is_401(self) -> None:
        response = self.client.get(LIST_URL, HTTP_AUTHORIZATION="Bearer nope")

        self.assertEqual(response.status_code, 401)
        self.assertEqual(response["WWW-Authenticate"], "Bearer")

    def test_non_ascii_token_is_401_not_500(self) -> None:
        response = self.client.get(LIST_URL, HTTP_AUTHORIZATION="Bearer tökén")

        self.assertEqual(response.status_code, 401)

    def test_other_scheme_and_malformed_headers_are_401(self) -> None:
        for header in (f"Token {TOKEN}", f"Basic {TOKEN}", "Bearer", f"Bearer {TOKEN} extra"):
            with self.subTest(header=header):
                response = self.client.get(LIST_URL, HTTP_AUTHORIZATION=header)
                self.assertEqual(response.status_code, 401)

    def test_scheme_is_case_insensitive(self) -> None:
        response = self.client.get(LIST_URL, HTTP_AUTHORIZATION=f"bearer {TOKEN}")

        self.assertEqual(response.status_code, 200)

    def test_every_method_and_route_requires_the_token(self) -> None:
        url = detail_url(self.ticket.pk)
        for method, target in (
            ("get", url),
            ("post", LIST_URL),
            ("put", url),
            ("patch", url),
            ("delete", url),
        ):
            with self.subTest(method=method, url=target):
                response = getattr(self.client, method)(target)
                self.assertEqual(response.status_code, 401)

    def test_health_endpoints_stay_public(self) -> None:
        self.assertEqual(self.client.get("/api/health/").status_code, 200)
        self.assertEqual(self.client.get("/api/health/ready/").status_code, 200)

    def test_token_is_not_echoed_in_error_responses(self) -> None:
        response = self.client.get(LIST_URL, HTTP_AUTHORIZATION=f"Bearer {TOKEN}x")

        self.assertNotIn(TOKEN, response.content.decode())


class ListAndRetrieveTests(ApiTestCase):
    def test_list_returns_tickets_newest_first(self) -> None:
        older = Ticket.objects.create(title="Older")
        newer = Ticket.objects.create(title="Newer")

        response = self.client.get(LIST_URL)

        self.assertEqual(response.status_code, 200)
        self.assertEqual([t["id"] for t in response.json()], [newer.pk, older.pk])

    def test_list_empty(self) -> None:
        response = self.client.get(LIST_URL)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), [])

    def test_list_query_count_is_constant(self) -> None:
        for i in range(3):
            Ticket.objects.create(title=f"T{i}", assignee=self.agent)
        with self.assertNumQueries(1):
            self.client.get(LIST_URL)

        for i in range(10):
            Ticket.objects.create(title=f"More{i}", assignee=self.agent)
        with self.assertNumQueries(1):
            response = self.client.get(LIST_URL)

        self.assertEqual(len(response.json()), 13)

    def test_retrieve_returns_all_fields(self) -> None:
        ticket = Ticket.objects.create(
            title="VPN down",
            description="Cannot connect",
            priority=Ticket.Priority.HIGH,
            assignee=self.agent,
        )

        response = self.client.get(detail_url(ticket.pk))

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(
            set(body),
            {
                "id",
                "title",
                "description",
                "priority",
                "status",
                "assignee",
                "assignee_username",
                "created_at",
                "updated_at",
            },
        )
        self.assertEqual(body["id"], ticket.pk)
        self.assertEqual(body["title"], "VPN down")
        self.assertEqual(body["priority"], "high")
        self.assertEqual(body["status"], "open")
        self.assertEqual(body["assignee"], self.agent.pk)
        self.assertEqual(body["assignee_username"], "agent")

    def test_unassigned_ticket_has_null_assignee_fields(self) -> None:
        ticket = Ticket.objects.create(title="Nobody")

        body = self.client.get(detail_url(ticket.pk)).json()

        self.assertIsNone(body["assignee"])
        self.assertIsNone(body["assignee_username"])

    def test_retrieve_unknown_id_is_404(self) -> None:
        self.assertEqual(self.client.get(detail_url(999999)).status_code, 404)


class CreateTests(ApiTestCase):
    def test_create_applies_defaults_and_trims_title(self) -> None:
        response = self.post({"title": "  Printer on fire  "})

        self.assertEqual(response.status_code, 201)
        body = response.json()
        self.assertEqual(body["title"], "Printer on fire")
        self.assertEqual(body["description"], "")
        self.assertEqual(body["priority"], "medium")
        self.assertEqual(body["status"], "open")
        self.assertIsNone(body["assignee"])
        ticket = Ticket.objects.get(pk=body["id"])
        self.assertEqual(ticket.title, "Printer on fire")

    def test_create_with_all_fields(self) -> None:
        response = self.post(
            {
                "title": "Disk full",
                "description": "  keeps its whitespace  ",
                "priority": "critical",
                "status": "in_progress",
                "assignee": self.agent.pk,
            }
        )

        self.assertEqual(response.status_code, 201)
        body = response.json()
        self.assertEqual(body["description"], "  keeps its whitespace  ")
        self.assertEqual(body["priority"], "critical")
        self.assertEqual(body["status"], "in_progress")
        self.assertEqual(body["assignee"], self.agent.pk)
        self.assertEqual(body["assignee_username"], "agent")

    def test_create_accepts_null_assignee(self) -> None:
        response = self.post({"title": "Ok", "assignee": None})

        self.assertEqual(response.status_code, 201)
        self.assertIsNone(response.json()["assignee"])

    def test_create_accepts_boundary_lengths(self) -> None:
        response = self.post(
            {"title": "t" * Ticket.TITLE_MAX_LENGTH, "description": "d" * DESCRIPTION_MAX_LENGTH}
        )

        self.assertEqual(response.status_code, 201)

    def assertInvalid(self, payload: dict[str, Any], field: str) -> None:
        response = self.post(payload)

        self.assertEqual(response.status_code, 400, response.content)
        self.assertIn(field, response.json())
        self.assertIsInstance(response.json()[field], list)
        self.assertEqual(Ticket.objects.count(), 0)

    def test_missing_title(self) -> None:
        self.assertInvalid({}, "title")

    def test_blank_and_whitespace_title(self) -> None:
        self.assertInvalid({"title": ""}, "title")
        self.assertInvalid({"title": "   \t\n "}, "title")

    def test_null_title(self) -> None:
        self.assertInvalid({"title": None}, "title")

    def test_too_long_title(self) -> None:
        self.assertInvalid({"title": "t" * (Ticket.TITLE_MAX_LENGTH + 1)}, "title")

    def test_title_longer_than_limit_only_through_padding_is_trimmed_first(self) -> None:
        response = self.post({"title": " " + "t" * Ticket.TITLE_MAX_LENGTH + " "})

        self.assertEqual(response.status_code, 201)

    def test_too_long_description(self) -> None:
        self.assertInvalid(
            {"title": "x", "description": "d" * (DESCRIPTION_MAX_LENGTH + 1)}, "description"
        )

    def test_null_description(self) -> None:
        self.assertInvalid({"title": "x", "description": None}, "description")

    def test_bad_priority(self) -> None:
        self.assertInvalid({"title": "x", "priority": "urgent"}, "priority")

    def test_bad_status(self) -> None:
        self.assertInvalid({"title": "x", "status": "done"}, "status")

    def test_nonexistent_assignee(self) -> None:
        self.assertInvalid({"title": "x", "assignee": 999999}, "assignee")

    def test_inactive_assignee(self) -> None:
        inactive = User.objects.create_user(username="gone", password=None, is_active=False)

        self.assertInvalid({"title": "x", "assignee": inactive.pk}, "assignee")

    def test_non_integer_assignee(self) -> None:
        self.assertInvalid({"title": "x", "assignee": "abc"}, "assignee")

    def test_unknown_field_is_rejected(self) -> None:
        self.assertInvalid({"title": "x", "colour": "red"}, "colour")

    def test_read_only_fields_are_rejected(self) -> None:
        for field, value in (
            ("id", 1),
            ("created_at", "2020-01-01T00:00:00Z"),
            ("updated_at", "2020-01-01T00:00:00Z"),
            ("assignee_username", "root"),
        ):
            with self.subTest(field=field):
                self.assertInvalid({"title": "x", field: value}, field)

    def test_non_object_body_is_400(self) -> None:
        for payload in ([], "text", 5):
            with self.subTest(payload=payload):
                response = self.post(payload)  # type: ignore[arg-type]
                self.assertEqual(response.status_code, 400)

    def test_malformed_json_is_400(self) -> None:
        response = self.client.post(LIST_URL, "{not json", content_type="application/json")

        self.assertEqual(response.status_code, 400)

    def test_non_json_content_type_is_415(self) -> None:
        response = self.client.post(
            LIST_URL, "title=x", content_type="application/x-www-form-urlencoded"
        )

        self.assertEqual(response.status_code, 415)

    def test_multiple_errors_are_reported_together(self) -> None:
        response = self.post({"title": " ", "priority": "nope"})

        self.assertEqual(response.status_code, 400)
        self.assertEqual(set(response.json()), {"title", "priority"})


class UpdateTests(ApiTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.ticket = Ticket.objects.create(
            title="Original",
            description="Keep me",
            priority=Ticket.Priority.LOW,
            assignee=self.agent,
        )

    def test_put_replaces_provided_fields(self) -> None:
        response = self.put(
            self.ticket.pk,
            {"title": " New title ", "priority": "high", "status": "resolved", "assignee": None},
        )

        self.assertEqual(response.status_code, 200)
        self.ticket.refresh_from_db()
        self.assertEqual(self.ticket.title, "New title")
        self.assertEqual(self.ticket.priority, "high")
        self.assertEqual(self.ticket.status, "resolved")
        self.assertIsNone(self.ticket.assignee)
        self.assertIsNone(response.json()["assignee_username"])

    def test_put_omitted_optional_fields_keep_their_value(self) -> None:
        self.put(self.ticket.pk, {"title": "Only title"})

        self.ticket.refresh_from_db()
        self.assertEqual(self.ticket.description, "Keep me")
        self.assertEqual(self.ticket.priority, "low")
        self.assertEqual(self.ticket.assignee, self.agent)

    def test_put_requires_title(self) -> None:
        response = self.put(self.ticket.pk, {"priority": "high"})

        self.assertEqual(response.status_code, 400)
        self.assertIn("title", response.json())

    def test_status_can_be_set_freely(self) -> None:
        # Transition rules are TD-009; for now any valid status is accepted.
        for status in ("closed", "open", "resolved"):
            with self.subTest(status=status):
                response = self.patch(self.ticket.pk, {"status": status})
                self.assertEqual(response.status_code, 200)

    def test_patch_changes_only_given_fields(self) -> None:
        response = self.patch(self.ticket.pk, {"priority": "critical"})

        self.assertEqual(response.status_code, 200)
        self.ticket.refresh_from_db()
        self.assertEqual(self.ticket.priority, "critical")
        self.assertEqual(self.ticket.title, "Original")
        self.assertEqual(self.ticket.description, "Keep me")
        self.assertEqual(self.ticket.assignee, self.agent)

    def test_patch_updates_updated_at_not_created_at(self) -> None:
        created_at, updated_at = self.ticket.created_at, self.ticket.updated_at

        self.patch(self.ticket.pk, {"title": "Renamed"})

        self.ticket.refresh_from_db()
        self.assertEqual(self.ticket.created_at, created_at)
        self.assertGreater(self.ticket.updated_at, updated_at)

    def test_patch_can_clear_assignee_and_description(self) -> None:
        response = self.patch(self.ticket.pk, {"assignee": None, "description": ""})

        self.assertEqual(response.status_code, 200)
        self.ticket.refresh_from_db()
        self.assertIsNone(self.ticket.assignee)
        self.assertEqual(self.ticket.description, "")

    def test_patch_invalid_payloads_are_400_and_change_nothing(self) -> None:
        inactive = User.objects.create_user(username="gone", password=None, is_active=False)
        cases = {
            "title": {"title": "   "},
            "description": {"description": "d" * (DESCRIPTION_MAX_LENGTH + 1)},
            "priority": {"priority": "urgent"},
            "status": {"status": "done"},
            "assignee": {"assignee": inactive.pk},
            "id": {"id": 99},
            "colour": {"colour": "red"},
        }
        for field, payload in cases.items():
            with self.subTest(field=field):
                response = self.patch(self.ticket.pk, payload)
                self.assertEqual(response.status_code, 400)
                self.assertIn(field, response.json())

        self.ticket.refresh_from_db()
        self.assertEqual(self.ticket.title, "Original")
        self.assertEqual(self.ticket.assignee, self.agent)

    def test_update_unknown_id_is_404(self) -> None:
        self.assertEqual(self.patch(999999, {"title": "x"}).status_code, 404)
        self.assertEqual(self.put(999999, {"title": "x"}).status_code, 404)


class MethodNotAllowedTests(ApiTestCase):
    def test_delete_is_405_and_ticket_survives(self) -> None:
        ticket = Ticket.objects.create(title="Keep")

        response = self.client.delete(detail_url(ticket.pk))

        self.assertEqual(response.status_code, 405)
        self.assertTrue(Ticket.objects.filter(pk=ticket.pk).exists())

    def test_collection_does_not_accept_put_patch_delete(self) -> None:
        for method in ("put", "patch", "delete"):
            with self.subTest(method=method):
                self.assertEqual(getattr(self.client, method)(LIST_URL).status_code, 405)

    def test_post_to_detail_is_405(self) -> None:
        ticket = Ticket.objects.create(title="x")

        self.assertEqual(self.client.post(detail_url(ticket.pk)).status_code, 405)
