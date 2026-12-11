from django.conf import settings
from django.db import models
from django.db.models import F, Q


class TicketPriority(models.TextChoices):
    LOW = "low", "Low"
    MEDIUM = "medium", "Medium"
    HIGH = "high", "High"
    CRITICAL = "critical", "Critical"


class TicketStatus(models.TextChoices):
    OPEN = "open", "Open"
    IN_PROGRESS = "in_progress", "In progress"
    RESOLVED = "resolved", "Resolved"
    CLOSED = "closed", "Closed"


class Ticket(models.Model):
    """A support request to be triaged, prioritized and resolved.

    Value rules (non-blank title, known priority and status) are enforced by
    database constraints as well as model validation, so they hold no matter
    how a row is written. Workflow rules such as allowed status transitions
    belong to the service layer (TD-009), not to this model.
    """

    TITLE_MAX_LENGTH = 200

    Priority = TicketPriority
    Status = TicketStatus

    title = models.CharField(max_length=TITLE_MAX_LENGTH)
    description = models.TextField(blank=True, default="")
    priority = models.CharField(max_length=16, choices=Priority.choices, default=Priority.MEDIUM)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.OPEN)
    # Deleting a user unassigns their tickets instead of deleting them.
    assignee = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_tickets",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        # The primary key breaks ties so the default ordering is stable.
        ordering = ("-created_at", "-id")
        # Plain B-tree indexes for filtering (TD-008) and the default ordering.
        indexes = (
            models.Index(fields=("status",), name="ticket_status_idx"),
            models.Index(fields=("priority",), name="ticket_priority_idx"),
            models.Index(fields=("-created_at", "-id"), name="ticket_created_id_idx"),
        )
        constraints = (
            models.CheckConstraint(
                condition=Q(title__regex=r"\S"),
                name="ticket_title_not_blank",
                violation_error_message="Title must not be blank.",
            ),
            models.CheckConstraint(
                condition=Q(priority__in=TicketPriority.values),
                name="ticket_priority_valid",
                violation_error_message="Unknown priority.",
            ),
            models.CheckConstraint(
                condition=Q(status__in=TicketStatus.values),
                name="ticket_status_valid",
                violation_error_message="Unknown status.",
            ),
            models.CheckConstraint(
                condition=Q(updated_at__gte=F("created_at")),
                name="ticket_updated_after_created",
            ),
        )

    def __str__(self) -> str:
        return f"#{self.pk} {self.title}"
