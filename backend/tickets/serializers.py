from typing import Any

from django.contrib.auth import get_user_model
from rest_framework import serializers

from tickets import rules
from tickets.models import Ticket

DESCRIPTION_MAX_LENGTH = 5000


class TicketSerializer(serializers.ModelSerializer):
    # Only active users can be assigned; inactive ids fail like unknown ones.
    assignee = serializers.PrimaryKeyRelatedField(
        queryset=get_user_model().objects.filter(is_active=True),
        allow_null=True,
        required=False,
    )
    assignee_username = serializers.CharField(
        source="assignee.username", read_only=True, allow_null=True
    )
    description = serializers.CharField(
        max_length=DESCRIPTION_MAX_LENGTH,
        allow_blank=True,
        required=False,
        trim_whitespace=False,
    )

    class Meta:
        model = Ticket
        fields = (
            "id",
            "title",
            "description",
            "priority",
            "status",
            "assignee",
            "assignee_username",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "created_at", "updated_at")

    def to_internal_value(self, data: Any) -> dict[str, Any]:
        # DRF silently drops unknown and read-only keys; reject them instead so
        # a typo or a forged "id"/"created_at" is visible to the client.
        if isinstance(data, dict):
            writable = {name for name, field in self.fields.items() if not field.read_only}
            errors = {
                key: ["This field is unknown or read-only."] for key in data if key not in writable
            }
            if errors:
                raise serializers.ValidationError(errors)
        return super().to_internal_value(data)

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        # Runs only when every field is individually valid. Rule errors from
        # different checks are merged so the client sees them all at once.
        errors: dict[str, list[str]] = {}
        try:
            if self.instance is None:
                self._validate_create(attrs)
            else:
                self._validate_update(self.instance, attrs, errors)
        except rules.RuleViolation as violation:
            _merge(errors, violation.errors)
        if errors:
            raise serializers.ValidationError(errors)
        return attrs

    @staticmethod
    def _validate_create(attrs: dict[str, Any]) -> None:
        rules.validate_creation(attrs.get("status", rules.INITIAL_STATUS))

    @staticmethod
    def _validate_update(
        instance: Ticket, attrs: dict[str, Any], errors: dict[str, list[str]]
    ) -> None:
        new_status = attrs.get("status", instance.status)
        new_assignee = attrs.get("assignee", instance.assignee)
        new_assignee_id = new_assignee.pk if new_assignee is not None else None
        changed = {
            name
            for name in ("title", "description", "priority")
            if name in attrs and attrs[name] != getattr(instance, name)
        }
        if new_assignee_id != instance.assignee_id:
            changed.add("assignee")

        checks = (
            lambda: rules.validate_transition(instance.status, new_status),
            lambda: rules.validate_closed_edit(
                current_status=instance.status, new_status=new_status, changed_fields=changed
            ),
            lambda: rules.validate_assignment(
                current_status=instance.status,
                new_status=new_status,
                current_assignee_id=instance.assignee_id,
                new_assignee_id=new_assignee_id,
            ),
        )
        for check in checks:
            try:
                check()
            except rules.RuleViolation as violation:
                _merge(errors, violation.errors)


def _merge(target: dict[str, list[str]], extra: dict[str, list[str]]) -> None:
    for field, messages in extra.items():
        target.setdefault(field, []).extend(m for m in messages if m not in target.get(field, []))
