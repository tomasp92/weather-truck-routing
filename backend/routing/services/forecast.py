"""Hourly forecasts, cached per 0.1 degree cell and UTC day."""

from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime, timedelta

from django.core.cache import cache

from routing import adapters
from routing.adapters.base import Hours

from .geo import Point
from .quota import reserve_weather_points
from .risk import Weather

CACHE_SECONDS = 30 * 60
HOUR = 3600

Cell = tuple[float, float]


def cell_of(point: Point) -> Cell:
    return (round(point[0], 1), round(point[1], 1))


def _cache_key(cell: Cell, day: date) -> str:
    return f"weather:{cell[0]}:{cell[1]}:{day.isoformat()}"


class Forecast:
    """Weather for a set of points over a time range."""

    def __init__(self, hours_by_cell: dict[Cell, Hours]):
        self._hours = hours_by_cell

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


def _fetch_and_cache(cells: list[Cell], days: list[date]) -> dict[str, Hours]:
    """The hours of each cell and day, by cache key.

    Each batch is cached on its own: if another one fails, trying again does not
    spend the weather quota on this one.
    """
    hours_by_cell = adapters.WEATHER_PROVIDER.fetch_hours(cells, days[0], days[-1])
    hours_by_key = {
        _cache_key(cell, day): _hours_of_day(hours, day)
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


def get_forecast(points: list[Point], start: datetime, end: datetime) -> Forecast:
    # One extra hour because Forecast.at() may need the hour that ends after `end`.
    first = start.astimezone(UTC).date()
    last = (end.astimezone(UTC) + timedelta(hours=1)).date()
    days = [first + timedelta(days=i) for i in range((last - first).days + 1)]
    cells = list(dict.fromkeys(cell_of(p) for p in points))

    cached = cache.get_many([_cache_key(cell, day) for cell in cells for day in days])
    missing = [c for c in cells if any(_cache_key(c, day) not in cached for day in days)]
    provider = adapters.WEATHER_PROVIDER
    size = provider.batch_size
    batches = [missing[i : i + size] for i in range(0, len(missing), size)]

    if batches:
        reserve_weather_points(len(missing), provider.points_per_minute)
        with ThreadPoolExecutor(max_workers=3) as pool:
            for hours_by_key in pool.map(lambda batch: _fetch_and_cache(batch, days), batches):
                cached |= hours_by_key

    by_cell: dict[Cell, Hours] = {}
    for cell in cells:
        by_cell[cell] = {}
        for day in days:
            by_cell[cell] |= cached[_cache_key(cell, day)]
    return Forecast(by_cell)
