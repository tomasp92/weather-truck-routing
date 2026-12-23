"""Keeps the app inside the weather provider's limit of points per minute."""

import time
from math import ceil
from threading import Lock

from django.core.cache import cache

from routing.exceptions import WeatherBusy

WINDOW_SECONDS = 60
CACHE_KEY = "weather-quota"

# Enough for the single process this runs in (see the Dockerfile).
_lock = Lock()


def reserve_weather_points(points: int, points_per_minute: int) -> None:
    """Take `points` from the last minute's quota, or say how long to wait."""
    with _lock:
        now = time.time()
        spent = [(when, n) for when, n in cache.get(CACHE_KEY, []) if when > now - WINDOW_SECONDS]
        excess = sum(n for _, n in spent) + points - points_per_minute
        if excess > 0:
            raise WeatherBusy(_seconds_until_free(excess, spent, now))
        cache.set(CACHE_KEY, [*spent, (now, points)], WINDOW_SECONDS)


def _seconds_until_free(excess: int, spent: list[tuple[float, int]], now: float) -> int:
    for when, points in spent:
        excess -= points
        if excess <= 0:
            return ceil(when + WINDOW_SECONDS - now)
    return WINDOW_SECONDS
