from django.db.models import QuerySet
from rest_framework import mixins, viewsets

from accounts.models import User
from accounts.serializers import UserSerializer


class UserViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    """Read-only list of active users (id, username) for assignee pickers."""

    serializer_class = UserSerializer

    def get_queryset(self) -> QuerySet[User]:
        return User.objects.filter(is_active=True).order_by("username", "id")
