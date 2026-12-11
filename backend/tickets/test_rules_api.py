from itertools import product
from typing import Any

from django.db import connection
from django.test.utils import CaptureQueriesContext

from tickets import rules
from tickets.models import Ticket, TicketStatus
from tickets.test_api import ApiTestCase, User

S = TicketStatus

CLOSED_MSG = [rules.MSG_CLOSED_READ_ONLY]


class RulesApiTestCase(ApiTestCase):
    def make(self, status: str = S.OPEN, *, assigned: bool = True, **extra: Any) -> Ticket:
        return Ticket.objects.create(
            title="Original",
            description="Body",
            priority=Ticket.Priority.LOW,
            status=status,
            assignee=self.agent if assigned else None,
            **extra,
        )

    def assertUnchanged(self, ticket: Ticket) -> None:
        before = Ticket.objects.get(pk=ticket.pk)
        self.assertEqual(
            (before.title, before.description, before.priority, before.status, before.assignee_id),
            (ticket.title, ticket.description, ticket.priority, ticket.status, ticket.assignee_id),
        )
        self.assertEqual(before.updated_at, ticket.updated_at)


class TransitionApiTests(RulesApiTestCase):
    def test_every_status_pair_through_patch_and_put(self) -> None:
        for current, new in product(S.values, repeat=2):
            for verb in ("patch", "put"):
                with self.subTest(current=current, new=new, verb=verb):
                    ticket = self.make(current)
                    payload: dict[str, Any] = {"status": new}
                    if verb == "put":
                        payload["title"] = ticket.title
                    response = getattr(self, verb)(ticket.pk, payload)

                    if current == new or new in rules.ALLOWED_TRANSITIONS[current]:
                        self.assertEqual(response.status_code, 200, response.content)
                        ticket.refresh_from_db()
                        self.assertEqual(ticket.status, new)
                    else:
                        self.assertEqual(response.status_code, 400, response.content)
                        self.assertEqual(
                            response.json(),
                            {"status": [f'Cannot change status from "{current}" to "{new}".']},
                        )
                        self.assertUnchanged(ticket)

    def test_invalid_jump_message_is_exact(self) -> None:
        ticket = self.make(S.OPEN)

        response = self.patch(ticket.pk, {"status": "resolved"})

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.json(), {"status": ['Cannot change status from "open" to "resolved".']}
        )

    def test_same_status_is_a_noop_that_still_applies_other_changes(self) -> None:
        ticket = self.make(S.RESOLVED)

        response = self.patch(ticket.pk, {"status": "resolved", "priority": "high"})

        self.assertEqual(response.status_code, 200)
        ticket.refresh_from_db()
        self.assertEqual((ticket.status, ticket.priority), ("resolved", "high"))

    def test_put_without_status_never_triggers_a_transition(self) -> None:
        ticket = self.make(S.RESOLVED)

        self.assertEqual(self.put(ticket.pk, {"title": "Renamed"}).status_code, 200)


class CreateRuleTests(RulesApiTestCase):
    def test_non_open_status_on_create_is_rejected(self) -> None:
        for status in (S.IN_PROGRESS, S.RESOLVED, S.CLOSED):
            with self.subTest(status=status):
                response = self.post({"title": "x", "status": status, "assignee": self.agent.pk})

                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.json(), {"status": [rules.MSG_CREATE_STATUS]})
        self.assertEqual(Ticket.objects.count(), 0)

    def test_explicit_open_status_is_accepted(self) -> None:
        response = self.post({"title": "x", "status": "open"})

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["status"], "open")

    def test_unknown_status_keeps_the_choice_error(self) -> None:
        response = self.post({"title": "x", "status": "done"})

        self.assertEqual(response.status_code, 400)
        self.assertIn("is not a valid choice", response.json()["status"][0])


class AssignmentApiTests(RulesApiTestCase):
    def test_start_without_assignee_is_rejected(self) -> None:
        ticket = self.make(S.OPEN, assigned=False)

        response = self.patch(ticket.pk, {"status": "in_progress"})

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json(), {"assignee": [rules.MSG_ASSIGNEE_REQUIRED]})
        self.assertUnchanged(ticket)

    def test_start_with_explicit_null_assignee_is_rejected(self) -> None:
        ticket = self.make(S.OPEN)

        response = self.patch(ticket.pk, {"status": "in_progress", "assignee": None})

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json(), {"assignee": [rules.MSG_ASSIGNEE_REQUIRED]})
        self.assertUnchanged(ticket)

    def test_start_with_existing_assignee_is_allowed(self) -> None:
        ticket = self.make(S.OPEN)

        self.assertEqual(self.patch(ticket.pk, {"status": "in_progress"}).status_code, 200)

    def test_assigning_in_the_same_request_allows_starting(self) -> None:
        ticket = self.make(S.OPEN, assigned=False)

        response = self.patch(ticket.pk, {"status": "in_progress", "assignee": self.agent.pk})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "in_progress")
        self.assertEqual(response.json()["assignee"], self.agent.pk)

    def test_reopening_a_resolved_ticket_without_assignee_is_rejected(self) -> None:
        ticket = self.make(S.RESOLVED, assigned=False)

        response = self.patch(ticket.pk, {"status": "in_progress"})

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json(), {"assignee": [rules.MSG_ASSIGNEE_REQUIRED]})

    def test_unassign_while_in_progress_is_rejected(self) -> None:
        ticket = self.make(S.IN_PROGRESS)

        for verb, payload in (
            ("patch", {"assignee": None}),
            ("put", {"title": "Original", "assignee": None}),
            ("patch", {"assignee": None, "status": "in_progress"}),
        ):
            with self.subTest(verb=verb, payload=payload):
                response = getattr(self, verb)(ticket.pk, payload)

                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.json(), {"assignee": [rules.MSG_CANNOT_UNASSIGN]})
                self.assertUnchanged(ticket)

    def test_unassign_while_open_is_allowed(self) -> None:
        ticket = self.make(S.OPEN)

        response = self.patch(ticket.pk, {"assignee": None})

        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.json()["assignee"])

    def test_return_to_queue_and_unassign_in_one_request_is_allowed(self) -> None:
        ticket = self.make(S.IN_PROGRESS)

        response = self.patch(ticket.pk, {"status": "open", "assignee": None})

        self.assertEqual(response.status_code, 200)

    def test_reassign_while_in_progress_is_allowed(self) -> None:
        other = User.objects.create_user(username="other", password=None)
        ticket = self.make(S.IN_PROGRESS)

        response = self.patch(ticket.pk, {"assignee": other.pk})

        self.assertEqual(response.status_code, 200)

    def test_legacy_unassigned_in_progress_ticket_can_still_be_edited(self) -> None:
        ticket = self.make(S.IN_PROGRESS, assigned=False)

        response = self.patch(ticket.pk, {"title": "Renamed"})

        self.assertEqual(response.status_code, 200)

    def test_inactive_assignee_is_still_rejected(self) -> None:
        inactive = User.objects.create_user(username="gone", password=None, is_active=False)
        ticket = self.make(S.OPEN, assigned=False)

        response = self.patch(ticket.pk, {"status": "in_progress", "assignee": inactive.pk})

        self.assertEqual(response.status_code, 400)
        self.assertEqual(set(response.json()), {"assignee"})
        self.assertNotEqual(response.json()["assignee"], [rules.MSG_ASSIGNEE_REQUIRED])
        self.assertUnchanged(ticket)

    def test_violations_are_reported_together(self) -> None:
        ticket = self.make(S.CLOSED, assigned=False)

        response = self.patch(ticket.pk, {"status": "in_progress"})

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.json(),
            {
                "status": ['Cannot change status from "closed" to "in_progress".'],
                "assignee": [rules.MSG_ASSIGNEE_REQUIRED],
            },
        )


class ClosedTicketTests(RulesApiTestCase):
    def test_each_field_is_read_only_on_a_closed_ticket(self) -> None:
        other = User.objects.create_user(username="other", password=None)
        ticket = self.make(S.CLOSED)
        cases: dict[str, Any] = {
            "title": "New",
            "description": "New body",
            "priority": "high",
            "assignee": other.pk,
        }
        for field, value in cases.items():
            for verb in ("patch", "put"):
                with self.subTest(field=field, verb=verb):
                    payload = {"title": "Original", field: value}
                    response = getattr(self, verb)(ticket.pk, payload)

                    self.assertEqual(response.status_code, 400, response.content)
                    self.assertEqual(response.json(), {field: CLOSED_MSG})
                    self.assertUnchanged(ticket)

    def test_unassigning_a_closed_ticket_is_rejected(self) -> None:
        ticket = self.make(S.CLOSED)

        response = self.patch(ticket.pk, {"assignee": None})

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json(), {"assignee": CLOSED_MSG})

    def test_several_changed_fields_are_all_reported(self) -> None:
        ticket = self.make(S.CLOSED)

        response = self.patch(ticket.pk, {"title": "New", "priority": "high"})

        self.assertEqual(response.json(), {"title": CLOSED_MSG, "priority": CLOSED_MSG})

    def test_repeating_current_values_is_a_noop(self) -> None:
        ticket = self.make(S.CLOSED)

        response = self.put(
            ticket.pk,
            {"title": "Original", "description": "Body", "priority": "low", "status": "closed"},
        )

        self.assertEqual(response.status_code, 200)

    def test_reopen_via_patch_and_put(self) -> None:
        for verb in ("patch", "put"):
            with self.subTest(verb=verb):
                ticket = self.make(S.CLOSED)
                payload: dict[str, Any] = {"status": "open"}
                if verb == "put":
                    payload["title"] = "Original"

                response = getattr(self, verb)(ticket.pk, payload)

                self.assertEqual(response.status_code, 200, response.content)
                ticket.refresh_from_db()
                self.assertEqual(ticket.status, "open")

    def test_reopen_with_another_field_change_is_rejected(self) -> None:
        ticket = self.make(S.CLOSED)

        response = self.patch(ticket.pk, {"status": "open", "title": "Renamed"})

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json(), {"title": [rules.MSG_REOPEN_ONLY_STATUS]})
        self.assertUnchanged(ticket)

    def test_reopen_then_edit_works(self) -> None:
        ticket = self.make(S.CLOSED)

        self.assertEqual(self.patch(ticket.pk, {"status": "open"}).status_code, 200)
        self.assertEqual(self.patch(ticket.pk, {"title": "Renamed"}).status_code, 200)

    def test_closing_with_other_changes_is_allowed_from_open(self) -> None:
        ticket = self.make(S.OPEN)

        response = self.patch(ticket.pk, {"status": "closed", "priority": "high"})

        self.assertEqual(response.status_code, 200)

    def test_full_lifecycle(self) -> None:
        ticket = self.make(S.OPEN, assigned=False)
        steps = (
            ({"status": "in_progress", "assignee": self.agent.pk}, 200),
            ({"status": "resolved"}, 200),
            ({"status": "in_progress"}, 200),
            ({"status": "resolved"}, 200),
            ({"status": "closed"}, 200),
            ({"title": "Late edit"}, 400),
            ({"status": "open"}, 200),
        )
        for payload, expected in steps:
            with self.subTest(payload=payload):
                self.assertEqual(self.patch(ticket.pk, payload).status_code, expected)


class LockingTests(RulesApiTestCase):
    def test_update_rereads_the_ticket_with_a_row_lock(self) -> None:
        ticket = self.make(S.OPEN)

        with CaptureQueriesContext(connection) as queries:
            self.patch(ticket.pk, {"priority": "high"})

        locking = [q["sql"] for q in queries if "FOR UPDATE" in q["sql"]]
        self.assertEqual(len(locking), 1, [q["sql"] for q in queries])
        self.assertIn('FROM "tickets_ticket"', locking[0])
        # Only the ticket row is locked, not the joined user.
        self.assertIn('FOR UPDATE OF "tickets_ticket"', locking[0])

    def test_reads_and_creates_do_not_lock(self) -> None:
        ticket = self.make(S.OPEN)

        with CaptureQueriesContext(connection) as queries:
            self.client.get(f"/api/tickets/{ticket.pk}/")
            self.client.get("/api/tickets/")
            self.post({"title": "x"})

        self.assertFalse([q for q in queries if "FOR UPDATE" in q["sql"]])

    def test_rejected_update_is_rolled_back(self) -> None:
        ticket = self.make(S.OPEN, assigned=False)

        self.patch(ticket.pk, {"status": "in_progress"})

        self.assertUnchanged(ticket)
