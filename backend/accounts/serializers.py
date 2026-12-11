from rest_framework import serializers

from accounts.models import User


class UserSerializer(serializers.ModelSerializer):
    """Minimal public shape of a user: just enough to pick an assignee."""

    class Meta:
        model = User
        fields = ("id", "username")
        read_only_fields = fields
