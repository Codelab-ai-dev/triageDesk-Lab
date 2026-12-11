from django.db.models import QuerySet
from rest_framework import mixins, viewsets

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
        return Ticket.objects.select_related("assignee")
