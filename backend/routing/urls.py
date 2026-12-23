from django.urls import path

from . import views

urlpatterns = [
    path("geocode/", views.geocode),
    path("routes/plan/", views.plan),
    path("routes/heatmap/", views.heatmap),
]
