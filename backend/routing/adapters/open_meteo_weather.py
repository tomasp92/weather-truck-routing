"""Hourly forecasts from Open-Meteo. Free, no key."""

from datetime import date

from routing.exceptions import UpstreamError
from routing.services.geo import Point

from .base import HourlyWeather, Hours
from .http import request_json

URL = "https://api.open-meteo.com/v1/forecast"
VARIABLES = ("wind_speed_10m", "wind_gusts_10m", "rain", "showers", "snowfall")


class OpenMeteoWeather:
    name = "Open-Meteo"
    batch_size = 100
    max_parallel_requests = 3
    points_per_minute = 600  # free plan

    def fetch_hours(self, points: list[Point], start: date, end: date) -> list[Hours]:
        params = {
            "latitude": ",".join(str(lat) for lat, _ in points),
            "longitude": ",".join(str(lon) for _, lon in points),
            "hourly": ",".join(VARIABLES),
            "wind_speed_unit": "mph",
            "precipitation_unit": "inch",  # applies to snowfall too (checked against the API)
            "timeformat": "unixtime",
            "timezone": "GMT",
            "start_date": start.isoformat(),
            "end_date": end.isoformat(),
        }
        status, data = request_json(
            "GET",
            URL,
            service="weather",
            params=params,
            # Its limits are per minute or longer. Waiting a second does not help.
            retry_if_too_many_requests=False,
        )
        if status != 200:
            raise UpstreamError("The weather service rejected the request. Try another date.")
        # A single point comes without the list.
        places = data if isinstance(data, list) else [data]
        return [self._hours(place["hourly"]) for place in places]

    def _hours(self, hourly: dict) -> Hours:
        rows = zip(*(hourly[name] for name in VARIABLES))
        return {time: self._weather(*row) for time, row in zip(hourly["time"], rows)}

    def _weather(self, wind, gust, rain, showers, snow) -> HourlyWeather:
        # Open-Meteo reports convective rain apart, as showers.
        total_rain = None if rain is None else round(rain + (showers or 0), 3)
        return HourlyWeather(wind_mph=wind, gust_mph=gust, rain_in=total_rain, snow_in=snow)
