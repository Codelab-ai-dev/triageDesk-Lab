from django.urls import include, path

urlpatterns = [
    path("api/health/", include("health.urls")),
    path("api/users/", include("accounts.urls")),
    path("api/tickets/", include("tickets.urls")),
]
