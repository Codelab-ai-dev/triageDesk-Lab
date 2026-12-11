from itertools import product

from django.test import SimpleTestCase

from tickets import rules
from tickets.models import TicketStatus

S = TicketStatus

# The documented table (docs/business-rules.md section 1), written out
# independently of rules.ALLOWED_TRANSITIONS so a wrong edit to either shows up.
DOCUMENTED_ALLOWED = {
    (S.OPEN, S.IN_PROGRESS),
    (S.OPEN, S.CLOSED),
    (S.IN_PROGRESS, S.RESOLVED),
    (S.IN_PROGRESS, S.OPEN),
    (S.RESOLVED, S.CLOSED),
    (S.RESOLVED, S.IN_PROGRESS),
    (S.CLOSED, S.OPEN),
}


class TransitionTests(SimpleTestCase):
    def test_every_status_pair_matches_the_documented_table(self) -> None:
        for current, new in product(S.values, repeat=2):
            with self.subTest(current=current, new=new):
                if current == new or (current, new) in DOCUMENTED_ALLOWED:
                    rules.validate_transition(current, new)
                else:
                    with self.assertRaises(rules.RuleViolation) as caught:
                        rules.validate_transition(current, new)
                    self.assertEqual(
                        caught.exception.errors,
                        {"status": [f'Cannot change status from "{current}" to "{new}".']},
                    )

    def test_table_covers_every_status_and_only_known_targets(self) -> None:
        self.assertEqual(set(rules.ALLOWED_TRANSITIONS), set(S.values))
        for targets in rules.ALLOWED_TRANSITIONS.values():
            self.assertLessEqual(targets, set(S.values))
        self.assertEqual(
            {(a, b) for a, targets in rules.ALLOWED_TRANSITIONS.items() for b in targets},
            DOCUMENTED_ALLOWED,
        )

    def test_table_is_read_only(self) -> None:
        with self.assertRaises(TypeError):
            rules.ALLOWED_TRANSITIONS["open"] = frozenset()  # type: ignore[index]


class CreationTests(SimpleTestCase):
    def test_only_open_is_allowed(self) -> None:
        for status in S.values:
            with self.subTest(status=status):
                if status == S.OPEN:
                    rules.validate_creation(status)
                else:
                    with self.assertRaises(rules.RuleViolation) as caught:
                        rules.validate_creation(status)
                    self.assertEqual(caught.exception.errors, {"status": [rules.MSG_CREATE_STATUS]})


class AssignmentTests(SimpleTestCase):
    def check(self, current: str, new: str, current_id: int | None, new_id: int | None) -> None:
        rules.validate_assignment(
            current_status=current,
            new_status=new,
            current_assignee_id=current_id,
            new_assignee_id=new_id,
        )

    def test_starting_work_requires_an_assignee(self) -> None:
        for current in (S.OPEN, S.RESOLVED):
            with self.subTest(current=current):
                with self.assertRaises(rules.RuleViolation) as caught:
                    self.check(current, S.IN_PROGRESS, None, None)
                self.assertEqual(
                    caught.exception.errors, {"assignee": [rules.MSG_ASSIGNEE_REQUIRED]}
                )
                self.check(current, S.IN_PROGRESS, None, 7)
                self.check(current, S.IN_PROGRESS, 7, 7)

    def test_cannot_unassign_while_staying_in_progress(self) -> None:
        with self.assertRaises(rules.RuleViolation) as caught:
            self.check(S.IN_PROGRESS, S.IN_PROGRESS, 7, None)
        self.assertEqual(caught.exception.errors, {"assignee": [rules.MSG_CANNOT_UNASSIGN]})

    def test_reassigning_while_in_progress_is_fine(self) -> None:
        self.check(S.IN_PROGRESS, S.IN_PROGRESS, 7, 8)

    def test_legacy_unassigned_in_progress_ticket_stays_editable(self) -> None:
        self.check(S.IN_PROGRESS, S.IN_PROGRESS, None, None)

    def test_unassigning_is_free_when_leaving_or_not_in_progress(self) -> None:
        self.check(S.IN_PROGRESS, S.OPEN, 7, None)
        self.check(S.IN_PROGRESS, S.RESOLVED, 7, None)
        self.check(S.OPEN, S.OPEN, 7, None)
        self.check(S.RESOLVED, S.RESOLVED, 7, None)
        self.check(S.OPEN, S.CLOSED, None, None)


class ClosedEditTests(SimpleTestCase):
    def test_changes_on_a_closed_ticket_are_rejected_per_field(self) -> None:
        with self.assertRaises(rules.RuleViolation) as caught:
            rules.validate_closed_edit(
                current_status=S.CLOSED, new_status=S.CLOSED, changed_fields={"title", "assignee"}
            )
        self.assertEqual(
            caught.exception.errors,
            {"assignee": [rules.MSG_CLOSED_READ_ONLY], "title": [rules.MSG_CLOSED_READ_ONLY]},
        )

    def test_reopening_with_other_changes_is_rejected(self) -> None:
        with self.assertRaises(rules.RuleViolation) as caught:
            rules.validate_closed_edit(
                current_status=S.CLOSED, new_status=S.OPEN, changed_fields={"priority"}
            )
        self.assertEqual(caught.exception.errors, {"priority": [rules.MSG_REOPEN_ONLY_STATUS]})

    def test_pure_reopen_and_no_change_are_fine(self) -> None:
        rules.validate_closed_edit(current_status=S.CLOSED, new_status=S.OPEN, changed_fields=())
        rules.validate_closed_edit(current_status=S.CLOSED, new_status=S.CLOSED, changed_fields=())

    def test_other_statuses_are_not_affected(self) -> None:
        for status in (S.OPEN, S.IN_PROGRESS, S.RESOLVED):
            rules.validate_closed_edit(
                current_status=status, new_status=status, changed_fields={"title"}
            )
