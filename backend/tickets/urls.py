from rest_framework.routers import SimpleRouter

from tickets.views import TicketViewSet

app_name = "tickets"

router = SimpleRouter()
router.register("", TicketViewSet, basename="ticket")

urlpatterns = router.urls
