"""Hourly forecasts, cached per provider, 0.1 degree cell and UTC day."""

import logging
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime, timedelta

from django.core.cache import cache

from routing import adapters
from routing.adapters.base import Hours, WeatherProvider
from routing.exceptions import UpstreamError, WeatherBusy

from .geo import Point
from .quota import reserve_weather_points
from .risk import Weather

logger = logging.getLogger(__name__)

CACHE_SECONDS = 30 * 60
# How long a provider that failed is left for last, so that nobody waits for it.
REST_SECONDS = 5 * 60
HOUR = 3600

Cell = tuple[float, float]


def cell_of(point: Point) -> Cell:
    return (round(point[0], 1), round(point[1], 1))


def _cache_key(provider: WeatherProvider, cell: Cell, day: date) -> str:
    return f"weather:{type(provider).__name__}:{cell[0]}:{cell[1]}:{day.isoformat()}"


def _rest_key(provider: WeatherProvider) -> str:
    return f"weather-rest:{type(provider).__name__}"


class Forecast:
    """Weather for a set of points over a time range."""

    def __init__(self, hours_by_cell: dict[Cell, Hours], provider_name: str):
        self._hours = hours_by_cell
        self.provider_name = provider_name

    def at(self, point: Point, when: datetime) -> Weather | None:
        """Conditions at a moment, or None if there is no forecast for it.

        Wind is instantaneous, so the nearest hour is used. Rain and snow are
        totals of the preceding hour, so the hour that contains `when` is the
        one that ends after it. An hourly total in inches is a rate in in/h.
        """
        hours = self._hours.get(cell_of(point), {})
        stamp = int(when.timestamp())
        wind_hour = hours.get((stamp + HOUR // 2) // HOUR * HOUR)
        rain_hour = hours.get((stamp // HOUR + 1) * HOUR)
        if wind_hour is None or rain_hour is None:
            return None
        if None in (wind_hour.wind_mph, rain_hour.rain_in, rain_hour.snow_in):
            return None
        return Weather(
            wind_mph=wind_hour.wind_mph,
            gust_mph=wind_hour.gust_mph,
            rain_in_h=rain_hour.rain_in,
            snow_in_h=rain_hour.snow_in,
        )


def get_forecast(points: list[Point], start: datetime, end: datetime) -> Forecast:
    """The forecast of the first provider that answers, for all the points.

    Providers are never mixed, so that the routes of a plan can be compared.
    """
    # One extra hour because Forecast.at() may need the hour that ends after `end`.
    first = start.astimezone(UTC).date()
    last = (end.astimezone(UTC) + timedelta(hours=1)).date()
    days = [first + timedelta(days=i) for i in range((last - first).days + 1)]
    cells = list(dict.fromkeys(cell_of(p) for p in points))

    first_failure: UpstreamError | WeatherBusy | None = None
    for provider in _providers_by_preference():
        try:
            return _forecast_from(provider, cells, days)
        except WeatherBusy as error:
            failure = error
        except UpstreamError as error:
            failure = error
            cache.set(_rest_key(provider), True, REST_SECONDS)
        logger.warning("No weather from %s, trying the next provider", provider.name)
        first_failure = first_failure or failure
    raise first_failure


def _providers_by_preference() -> list[WeatherProvider]:
    """In the usual order, but those that failed a moment ago go last."""
    return sorted(
        adapters.WEATHER_PROVIDERS,
        key=lambda provider: cache.get(_rest_key(provider), False),
    )


def _forecast_from(provider: WeatherProvider, cells: list[Cell], days: list[date]) -> Forecast:
    keys_by_cell = {cell: [_cache_key(provider, cell, day) for day in days] for cell in cells}
    hours_by_key = cache.get_many([key for keys in keys_by_cell.values() for key in keys])
    missing = [
        cell for cell, keys in keys_by_cell.items() if any(key not in hours_by_key for key in keys)
    ]
    if missing:
        hours_by_key |= _fetch_missing(provider, missing, days)

    hours_by_cell: dict[Cell, Hours] = {}
    for cell, keys in keys_by_cell.items():
        hours_by_cell[cell] = {}
        for key in keys:
            hours_by_cell[cell] |= hours_by_key[key]
    return Forecast(hours_by_cell, provider.name)


def _fetch_missing(
    provider: WeatherProvider, cells: list[Cell], days: list[date]
) -> dict[str, Hours]:
    reserve_weather_points(provider, len(cells))
    size = provider.batch_size
    batches = [cells[i : i + size] for i in range(0, len(cells), size)]
    hours_by_key: dict[str, Hours] = {}
    with ThreadPoolExecutor(max_workers=provider.max_parallel_requests) as pool:
        for batch in pool.map(lambda batch: _fetch_and_cache(provider, batch, days), batches):
            hours_by_key |= batch
    return hours_by_key


def _fetch_and_cache(
    provider: WeatherProvider, cells: list[Cell], days: list[date]
) -> dict[str, Hours]:
    """The hours of each cell and day, by cache key.

    Each batch is cached on its own: if another one fails, trying again does not
    spend the weather quota on this one.
    """
    hours_by_cell = provider.fetch_hours(cells, days[0], days[-1])
    hours_by_key = {
        _cache_key(provider, cell, day): _hours_of_day(hours, day)
        for cell, hours in zip(cells, hours_by_cell, strict=True)
        for day in days
    }
    cache.set_many(hours_by_key, CACHE_SECONDS)
    return hours_by_key


def _hours_of_day(hours: Hours, day: date) -> Hours:
    return {
        timestamp: weather
        for timestamp, weather in hours.items()
        if datetime.fromtimestamp(timestamp, UTC).date() == day
    }
