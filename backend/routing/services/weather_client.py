"""Hourly forecasts from Open-Meteo, cached per 0.1 degree cell and UTC day."""

from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime, timedelta

from django.core.cache import cache

from routing.exceptions import UpstreamError

from .geo import Point
from .http import request_json
from .risk import Weather

URL = "https://api.open-meteo.com/v1/forecast"
VARIABLES = ("wind_speed_10m", "wind_gusts_10m", "rain", "showers", "snowfall")
BATCH_SIZE = 100
CACHE_SECONDS = 30 * 60
HOUR = 3600

Cell = tuple[float, float]
Hours = dict[int, tuple]  # epoch second of the hour -> values in VARIABLES order


def cell_of(point: Point) -> Cell:
    return (round(point[0], 1), round(point[1], 1))


def _key(cell: Cell, day: date) -> str:
    return f"weather:{cell[0]}:{cell[1]}:{day.isoformat()}"


def _fetch(cells: list[Cell], start: date, end: date) -> list[Hours]:
    params = {
        "latitude": ",".join(str(c[0]) for c in cells),
        "longitude": ",".join(str(c[1]) for c in cells),
        "hourly": ",".join(VARIABLES),
        "wind_speed_unit": "mph",
        "precipitation_unit": "inch",  # applies to snowfall too (checked against the API)
        "timeformat": "unixtime",
        "timezone": "GMT",
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
    }
    status, data = request_json("GET", URL, service="weather", params=params)
    if status != 200:
        raise UpstreamError("The weather service rejected the request. Try another date.")
    places = data if isinstance(data, list) else [data]
    return [
        dict(zip(p["hourly"]["time"], zip(*(p["hourly"][v] for v in VARIABLES))))
        for p in places
    ]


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
        wind_row = hours.get((stamp + HOUR // 2) // HOUR * HOUR)
        rain_row = hours.get((stamp // HOUR + 1) * HOUR)
        if wind_row is None or rain_row is None:
            return None
        wind, gust = wind_row[:2]
        rain, showers, snow = rain_row[2:]
        if None in (wind, rain, snow):
            return None
        return Weather(
            wind_mph=wind, gust_mph=gust, rain_in_h=round(rain + (showers or 0), 3), snow_in_h=snow
        )


def get_forecast(points: list[Point], start: datetime, end: datetime) -> Forecast:
    # One extra hour because Forecast.at() may need the hour that ends after `end`.
    first = start.astimezone(UTC).date()
    last = (end.astimezone(UTC) + timedelta(hours=1)).date()
    days = [first + timedelta(days=i) for i in range((last - first).days + 1)]
    cells = list(dict.fromkeys(cell_of(p) for p in points))

    cached = cache.get_many([_key(cell, day) for cell in cells for day in days])
    missing = [c for c in cells if any(_key(c, day) not in cached for day in days)]
    batches = [missing[i : i + BATCH_SIZE] for i in range(0, len(missing), BATCH_SIZE)]

    if batches:
        with ThreadPoolExecutor(max_workers=3) as pool:
            results = pool.map(lambda batch: _fetch(batch, first, last), batches)
            for batch, places in zip(batches, results):
                for cell, hours in zip(batch, places, strict=True):
                    for day in days:
                        cached[_key(cell, day)] = {
                            t: row
                            for t, row in hours.items()
                            if datetime.fromtimestamp(t, UTC).date() == day
                        }
        fresh = {_key(c, day): cached[_key(c, day)] for c in missing for day in days}
        cache.set_many(fresh, CACHE_SECONDS)

    by_cell: dict[Cell, Hours] = {}
    for cell in cells:
        by_cell[cell] = {}
        for day in days:
            by_cell[cell] |= cached[_key(cell, day)]
    return Forecast(by_cell)
