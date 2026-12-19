"""مسیرهای بخش بیوریتم."""
from django.urls import path

from . import views

app_name = "biorhythm"

urlpatterns = [
    path("", views.BiorhythmHomeView.as_view(), name="home"),
]
