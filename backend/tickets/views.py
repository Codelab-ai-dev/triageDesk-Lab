from typing import Any

from django.db import transaction
from django.db.models import QuerySet
from rest_framework import mixins, viewsets
from rest_framework.request import Request
from rest_framework.response import Response

from tickets.models import Ticket
from tickets.serializers import TicketSerializer


class TicketViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    """Ticket list/detail/create/update. Deliberately no delete (405)."""

    serializer_class = TicketSerializer

    def get_queryset(self) -> QuerySet[Ticket]:
        # select_related keeps the list at a constant number of queries.
        queryset = Ticket.objects.select_related("assignee")
        if self.action in ("update", "partial_update"):
            # Lock only the ticket row (not the joined user) so concurrent
            # updates are validated one after another against the committed state.
            queryset = queryset.select_for_update(of=("self",))
        return queryset

    def update(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        # The row lock lives as long as this transaction: it covers the
        # re-read, rule validation and save. PATCH reaches here via
        # partial_update, which delegates to update().
        with transaction.atomic():
            return super().update(request, *args, **kwargs)
