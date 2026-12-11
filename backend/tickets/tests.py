from datetime import timedelta
from io import StringIO

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db import DataError, IntegrityError, connection, transaction
from django.db.migrations.executor import MigrationExecutor
from django.test import TestCase, TransactionTestCase

from tickets.models import Ticket

User = get_user_model()


class TicketDefaultsTests(TestCase):
    def test_new_ticket_gets_defaults(self) -> None:
        ticket = Ticket.objects.create(title="Printer is on fire")

        self.assertEqual(ticket.status, Ticket.Status.OPEN)
        self.assertEqual(ticket.priority, Ticket.Priority.MEDIUM)
        self.assertEqual(ticket.description, "")
        self.assertIsNone(ticket.assignee)
        self.assertIsNotNone(ticket.created_at)
        self.assertGreaterEqual(ticket.updated_at, ticket.created_at)

    def test_str_includes_id_and_title(self) -> None:
        ticket = Ticket.objects.create(title="VPN down")

        self.assertEqual(str(ticket), f"#{ticket.pk} VPN down")


class TicketTimestampTests(TestCase):
    def test_updated_at_changes_on_save_but_created_at_does_not(self) -> None:
        ticket = Ticket.objects.create(title="Slow laptop")
        created_at, updated_at = ticket.created_at, ticket.updated_at

        ticket.priority = Ticket.Priority.HIGH
        ticket.save()
        ticket.refresh_from_db()

        self.assertEqual(ticket.created_at, created_at)
        self.assertGreater(ticket.updated_at, updated_at)

    def test_default_ordering_is_newest_first_with_stable_tiebreak(self) -> None:
        first = Ticket.objects.create(title="First")
        second = Ticket.objects.create(title="Second")
        same_time = Ticket.objects.create(title="Same time as second")
        Ticket.objects.filter(pk=same_time.pk).update(created_at=second.created_at)

        self.assertEqual(list(Ticket.objects.all()), [same_time, second, first])


class TicketAssigneeTests(TestCase):
    def setUp(self) -> None:
        self.agent = User.objects.create_user(username="agent", password=None)

    def test_ticket_can_be_assigned(self) -> None:
        ticket = Ticket.objects.create(title="Reset password", assignee=self.agent)

        self.assertEqual(list(self.agent.assigned_tickets.all()), [ticket])

    def test_deleting_assignee_unassigns_ticket(self) -> None:
        ticket = Ticket.objects.create(title="Reset password", assignee=self.agent)

        self.agent.delete()
        ticket.refresh_from_db()

        self.assertIsNone(ticket.assignee)


class TicketDatabaseConstraintTests(TestCase):
    """Constraints must hold even when model validation is bypassed."""

    def assert_rejected(self, **fields: object) -> None:
        with self.assertRaises(IntegrityError), transaction.atomic():
            Ticket.objects.create(**{"title": "Valid title", **fields})

    def test_rejects_empty_title(self) -> None:
        self.assert_rejected(title="")

    def test_rejects_whitespace_only_title(self) -> None:
        self.assert_rejected(title=" \t\n ")

    def test_rejects_unknown_priority(self) -> None:
        self.assert_rejected(priority="urgent")

    def test_rejects_unknown_status(self) -> None:
        self.assert_rejected(status="archived")

    def test_rejects_updated_before_created(self) -> None:
        ticket = Ticket.objects.create(title="Valid title")

        with self.assertRaises(IntegrityError), transaction.atomic():
            Ticket.objects.filter(pk=ticket.pk).update(
                updated_at=ticket.created_at - timedelta(seconds=1)
            )

    def test_rejects_title_longer_than_limit(self) -> None:
        with self.assertRaises(DataError), transaction.atomic():
            Ticket.objects.create(title="x" * (Ticket.TITLE_MAX_LENGTH + 1))

    def test_accepts_every_declared_priority_and_status(self) -> None:
        for priority in Ticket.Priority.values:
            for status in Ticket.Status.values:
                Ticket.objects.create(title="Combo", priority=priority, status=status)

        self.assertEqual(
            Ticket.objects.count(), len(Ticket.Priority.values) * len(Ticket.Status.values)
        )


class TicketValidationTests(TestCase):
    """full_clean reports the same rules as user-facing errors."""

    def test_valid_ticket_passes(self) -> None:
        Ticket(title="Valid", description="Details", priority="high", status="open").full_clean()

    def test_blank_title_is_invalid(self) -> None:
        with self.assertRaises(ValidationError) as ctx:
            Ticket(title="   ").full_clean()

        self.assertIn("Title must not be blank.", ctx.exception.messages)

    def test_unknown_choices_are_invalid(self) -> None:
        with self.assertRaises(ValidationError) as ctx:
            Ticket(title="Valid", priority="urgent", status="archived").full_clean()

        self.assertIn("priority", ctx.exception.message_dict)
        self.assertIn("status", ctx.exception.message_dict)

    def test_title_longer_than_limit_is_invalid(self) -> None:
        with self.assertRaises(ValidationError) as ctx:
            Ticket(title="x" * (Ticket.TITLE_MAX_LENGTH + 1)).full_clean()

        self.assertIn("title", ctx.exception.message_dict)


class TicketMigrationTests(TransactionTestCase):
    def test_models_and_migrations_are_in_sync(self) -> None:
        output = StringIO()

        call_command("makemigrations", "tickets", "--check", "--dry-run", stdout=output)

        self.assertIn("No changes detected", output.getvalue())

    def test_migrations_apply_and_roll_back(self) -> None:
        table = Ticket._meta.db_table
        executor = MigrationExecutor(connection)
        latest = executor.loader.graph.leaf_nodes("tickets")

        executor.migrate([("tickets", None)])
        self.assertNotIn(table, connection.introspection.table_names())

        executor = MigrationExecutor(connection)
        executor.migrate(latest)
        self.assertIn(table, connection.introspection.table_names())

        with connection.cursor() as cursor:
            constraints = connection.introspection.get_constraints(cursor, table)
        self.assertTrue(
            {
                "ticket_title_not_blank",
                "ticket_priority_valid",
                "ticket_status_valid",
                "ticket_updated_after_created",
            }.issubset(constraints)
        )


class CiFailureDemoTests(TestCase):
    def test_deliberate_failure(self):
        self.assertEqual(1, 2)
