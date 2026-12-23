"""Keeps the app inside each weather provider's limit of points per minute."""

import time
from math import ceil
from threading import Lock

from django.core.cache import cache

from routing import adapters
from routing.adapters.base import WeatherProvider
from routing.exceptions import WeatherBusy

WINDOW_SECONDS = 60

# Enough for the single process this runs in (see the Dockerfile).
_lock = Lock()


def lowest_points_per_minute() -> int:
    """What a plan and its heatmap can ask for, whichever provider answers."""
    limits = [provider.points_per_minute for provider in adapters.WEATHER_PROVIDERS]
    return min(limit for limit in limits if limit is not None)


def reserve_weather_points(provider: WeatherProvider, points: int) -> None:
    """Take `points` from the provider's last minute, or say how long to wait."""
    if provider.points_per_minute is None:
        return
    cache_key = f"weather-quota:{type(provider).__name__}"
    with _lock:
        now = time.time()
        spent = [(when, n) for when, n in cache.get(cache_key, []) if when > now - WINDOW_SECONDS]
        excess = sum(n for _, n in spent) + points - provider.points_per_minute
        if excess > 0:
            raise WeatherBusy(_seconds_until_free(excess, spent, now))
        cache.set(cache_key, [*spent, (now, points)], WINDOW_SECONDS)


def _seconds_until_free(excess: int, spent: list[tuple[float, int]], now: float) -> int:
    for when, points in spent:
        excess -= points
        if excess <= 0:
            return ceil(when + WINDOW_SECONDS - now)
    return WINDOW_SECONDS
