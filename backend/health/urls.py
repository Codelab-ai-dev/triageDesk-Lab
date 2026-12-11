from django.urls import path

from health.views import HealthView, ReadinessView

app_name = "health"

urlpatterns = [
    path("", HealthView.as_view(), name="health"),
    path("ready/", ReadinessView.as_view(), name="ready"),
]
