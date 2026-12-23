"""Keeps the app inside the weather provider's limit of points per minute."""

import time
from math import ceil
from threading import Lock

from django.core.cache import cache

from routing.exceptions import WeatherBusy

WINDOW_SECONDS = 60
KEY = "weather-quota"

# Enough for the single process this runs in (see the Dockerfile).
_lock = Lock()


def reserve(points: int, limit: int) -> None:
    """Take `points` from the last minute's quota, or say how long to wait."""
    with _lock:
        now = time.time()
        spent = [(when, n) for when, n in cache.get(KEY, []) if when > now - WINDOW_SECONDS]
        excess = sum(n for _, n in spent) + points - limit
        if excess > 0:
            raise WeatherBusy(_seconds_until_free(excess, spent, now))
        cache.set(KEY, [*spent, (now, points)], WINDOW_SECONDS)


def _seconds_until_free(excess: int, spent: list[tuple[float, int]], now: float) -> int:
    for when, points in spent:
        excess -= points
        if excess <= 0:
            return ceil(when + WINDOW_SECONDS - now)
    return WINDOW_SECONDS
