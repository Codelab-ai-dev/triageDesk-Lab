from typing import Any

from django.contrib.auth import get_user_model
from rest_framework import serializers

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
