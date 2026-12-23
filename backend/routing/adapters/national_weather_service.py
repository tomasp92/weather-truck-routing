"""Forecasts from the US National Weather Service. Free, no key, US only.

Wind comes by the hour. Rain and snow come as totals of about six hours, and
only for the next three to seven days, depending on the local office.
"""

import re
from datetime import UTC, date, datetime, timedelta

from django.core.cache import cache

from routing.exceptions import UpstreamError
from routing.services.geo import Point

from .base import HourlyWeather, Hours
from .http import request_json

URL = "https://api.weather.gov/points/"
SERVICE = "backup weather"
GRID_URL_CACHE_SECONDS = 7 * 24 * 3600  # the grid of a place rarely changes

HOUR = 3600
KM_PER_MILE = 1.609344
MM_PER_INCH = 25.4

# A start and an ISO 8601 duration: "2026-12-24T06:00:00+00:00/P1DT6H".
PERIOD = re.compile(r"(?P<start>[^/]+)/P(?:(?P<days>\d+)D)?(?:T(?:(?P<hours>\d+)H)?)?")


class NationalWeatherService:
    name = "the National Weather Service"
    batch_size = 1  # it has no request for several places
    max_parallel_requests = 16
    points_per_minute = None  # it does not publish its limit

    def fetch_hours(self, points: list[Point], start: date, end: date) -> list[Hours]:
        return [self._fetch_place(point, start, end) for point in points]

    def _fetch_place(self, point: Point, start: date, end: date) -> Hours:
        grid_url = self._find_grid_url(point)
        if grid_url is None:
            return {}
        status, grid = request_json("GET", grid_url, service=SERVICE)
        if status != 200:
            raise UpstreamError("The backup weather service rejected the request.")
        first_hour = datetime(start.year, start.month, start.day, tzinfo=UTC)
        last_hour = datetime(end.year, end.month, end.day, 23, tzinfo=UTC)
        return self._hours(grid["properties"], first_hour, last_hour)

    def _find_grid_url(self, point: Point) -> str | None:
        """The address of the place's forecast, or None if it is outside the US."""
        place = f"{point[0]:g},{point[1]:g}"
        cache_key = f"nws-grid:{place}"
        if cached := cache.get(cache_key):
            return cached
        status, data = request_json("GET", URL + place, service=SERVICE)
        if status == 404:
            return None
        if status != 200:
            raise UpstreamError("The backup weather service rejected the request.")
        grid_url = data["properties"]["forecastGridData"]
        cache.set(cache_key, grid_url, GRID_URL_CACHE_SECONDS)
        return grid_url

    def _hours(self, grid: dict, first_hour: datetime, last_hour: datetime) -> Hours:
        wind = self._values_by_hour(grid["windSpeed"])
        gust = self._values_by_hour(grid["windGust"])
        # It includes the water of the snow. That never changes the risk, because
        # the snow itself always scores the same or higher.
        rain = self._hourly_share_of_totals(grid["quantitativePrecipitation"])
        snow = self._hourly_share_of_totals(grid["snowfallAmount"])

        timestamps = range(int(first_hour.timestamp()), int(last_hour.timestamp()) + 1, HOUR)
        return {
            timestamp: HourlyWeather(
                wind_mph=_convert(wind.get(timestamp), KM_PER_MILE, decimals=1),
                gust_mph=_convert(gust.get(timestamp), KM_PER_MILE, decimals=1),
                rain_in=_convert(rain.get(timestamp), MM_PER_INCH, decimals=3),
                snow_in=_convert(snow.get(timestamp), MM_PER_INCH, decimals=3),
            )
            for timestamp in timestamps
        }

    def _values_by_hour(self, series: dict) -> dict[int, float | None]:
        """A value holds for every hour of its period."""
        return {
            start + hour * HOUR: value
            for start, hours, value in self._periods(series)
            for hour in range(hours)
        }

    def _hourly_share_of_totals(self, series: dict) -> dict[int, float | None]:
        """A total is split evenly, by the end of each hour, as HourlyWeather needs."""
        return {
            start + (hour + 1) * HOUR: None if total is None else total / hours
            for start, hours, total in self._periods(series)
            for hour in range(hours)
        }

    def _periods(self, series: dict) -> list[tuple[int, int, float | None]]:
        """The start (epoch seconds), length in hours and value of each period."""
        periods = []
        for item in series["values"]:
            match = PERIOD.fullmatch(item["validTime"])
            length = timedelta(
                days=int(match["days"] or 0),
                hours=int(match["hours"] or 0),
            )
            start = int(datetime.fromisoformat(match["start"]).timestamp())
            periods.append((start, int(length.total_seconds()) // HOUR, item["value"]))
        return periods


def _convert(value: float | None, units_per_result: float, decimals: int) -> float | None:
    return None if value is None else round(value / units_per_result, decimals)
