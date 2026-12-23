"""Limits per IP address. The rates are in the settings."""

from rest_framework.throttling import AnonRateThrottle


class PlaceThrottle(AnonRateThrottle):
    scope = "places"


class PlanThrottle(AnonRateThrottle):
    scope = "plan"


class HeatmapThrottle(AnonRateThrottle):
    scope = "heatmap"
