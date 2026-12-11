"""Ticket workflow rules: pure functions, no database or HTTP.

The rules depend on a ticket's previous state, so they cannot be database
constraints. See docs/business-rules.md for the written requirements.
"""

from collections.abc import Collection, Mapping
from types import MappingProxyType

from tickets.models import TicketStatus

S = TicketStatus

# Single source of truth for status changes. Staying on the same status is a
# no-op handled by validate_transition, so it is not listed here.
ALLOWED_TRANSITIONS: Mapping[str, frozenset[str]] = MappingProxyType(
    {
        S.OPEN: frozenset({S.IN_PROGRESS, S.CLOSED}),
        S.IN_PROGRESS: frozenset({S.RESOLVED, S.OPEN}),
        S.RESOLVED: frozenset({S.CLOSED, S.IN_PROGRESS}),
        S.CLOSED: frozenset({S.OPEN}),
    }
)

INITIAL_STATUS = S.OPEN

MSG_CREATE_STATUS = 'A new ticket must start as "open".'
MSG_ASSIGNEE_REQUIRED = "An assignee is required to start work on a ticket."
MSG_CANNOT_UNASSIGN = "A ticket in progress cannot be unassigned."
MSG_CLOSED_READ_ONLY = "A closed ticket cannot be edited. Reopen it first."
MSG_REOPEN_ONLY_STATUS = "Only the status may change when reopening a ticket."


class RuleViolation(Exception):
    """One or more business rules were broken; maps field name to messages."""

    def __init__(self, errors: Mapping[str, list[str]]) -> None:
        super().__init__(errors)
        self.errors = dict(errors)


def _violation(field: str, message: str) -> RuleViolation:
    return RuleViolation({field: [message]})


def validate_creation(status: str) -> None:
    if status != INITIAL_STATUS:
        raise _violation("status", MSG_CREATE_STATUS)


def validate_transition(current: str, new: str) -> None:
    if current != new and new not in ALLOWED_TRANSITIONS[current]:
        raise _violation("status", f'Cannot change status from "{current}" to "{new}".')


def validate_assignment(
    *,
    current_status: str,
    new_status: str,
    current_assignee_id: int | None,
    new_assignee_id: int | None,
) -> None:
    """Check assignee rules; `new_*` are the values the ticket will end up with."""
    if new_status != S.IN_PROGRESS:
        return
    if current_status != S.IN_PROGRESS:
        if new_assignee_id is None:
            raise _violation("assignee", MSG_ASSIGNEE_REQUIRED)
    elif current_assignee_id is not None and new_assignee_id is None:
        # A legacy unassigned in-progress ticket (assignee deleted) stays
        # editable; only removing an assignee is rejected.
        raise _violation("assignee", MSG_CANNOT_UNASSIGN)


def validate_closed_edit(
    *, current_status: str, new_status: str, changed_fields: Collection[str]
) -> None:
    """A closed ticket only allows reopening, and reopening changes only status.

    `changed_fields` lists the non-status fields whose value actually differs.
    """
    if current_status != S.CLOSED or not changed_fields:
        return
    message = MSG_REOPEN_ONLY_STATUS if new_status == S.OPEN else MSG_CLOSED_READ_ONLY
    raise RuleViolation({field: [message] for field in sorted(changed_fields)})
