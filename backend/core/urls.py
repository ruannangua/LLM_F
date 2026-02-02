from django.urls import path
from .views import HealthView, EchoView

urlpatterns = [
    path("health", HealthView.as_view()),
    path("echo", EchoView.as_view()),
]
