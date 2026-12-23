"""Forecasts from the US National Weather Service. Free, no key, US only.

It uses the National Digital Forecast Database, which answers many places in one
request: https://digital.weather.gov/xml/. Rain and snow come as totals of about
six hours, and only for the next three to seven days.
"""

from datetime import UTC, date, datetime, timedelta
from xml.etree.ElementTree import Element

from routing.exceptions import UpstreamError
from routing.services.geo import Point

from .base import HourlyWeather, Hours
from .http import request_xml

URL = "https://digital.weather.gov/xml/sample_products/browser_interface/ndfdXMLclient.php"

Periods = list[tuple[int, int | None]]  # start and end, in epoch seconds
ValuesByHour = dict[int, float]

HOUR = 3600
MPH_PER_KNOT = 1.150779
# Wind is given for a moment, every one to six hours. It holds until the next one.
MAX_HOURS_BETWEEN_WINDS = 6
# The first one is for the next hour or so, but a trip can leave right now.
HOURS_BEFORE_FIRST_WIND = 3


class NationalWeatherService:
    name = "the National Weather Service"
    batch_size = 50  # it accepts more, but several smaller requests at once are faster
    max_parallel_requests = 4
    points_per_minute = None  # it only asks not to repeat a place within half an hour

    def fetch_hours(self, points: list[Point], start: date, end: date) -> list[Hours]:
        params = {
            "listLatLon": " ".join(f"{lat:.2f},{lon:.2f}" for lat, lon in points),
            "product": "time-series",
            # In each place's local time, which is behind UTC in all the US.
            "begin": f"{start - timedelta(days=1)}T00:00:00",
            "end": f"{end}T23:59:59",
            "Unit": "e",  # inches and knots
            "wspd": "wspd",
            "wgust": "wgust",
            "qpf": "qpf",
            "snow": "snow",
        }
        document = request_xml("GET", URL, service="backup weather", params=params)
        periods_by_layout = {
            layout.findtext("layout-key"): _periods(layout)
            for layout in document.iter("time-layout")
        }
        forecast_by_place = {
            forecast.get("applicable-location"): forecast
            for forecast in document.iter("parameters")
        }
        if len(forecast_by_place) < len(points):
            raise UpstreamError("The backup weather service rejected the request.")
        hours = _hours_between(start, end)
        # It names the places by their order in the request: point1, point2...
        return [
            _hourly_weather(forecast_by_place[f"point{number}"], periods_by_layout, hours)
            for number in range(1, len(points) + 1)
        ]


def _hours_between(start: date, end: date) -> range:
    first = datetime(start.year, start.month, start.day, tzinfo=UTC)
    last = datetime(end.year, end.month, end.day, 23, tzinfo=UTC)
    return range(int(first.timestamp()), int(last.timestamp()) + 1, HOUR)


def _periods(layout: Element) -> Periods:
    """Moments, such as those of the wind, have no end."""
    starts = [_timestamp(element) for element in layout.iter("start-valid-time")]
    ends = [_timestamp(element) for element in layout.iter("end-valid-time")]
    return list(zip(starts, ends or [None] * len(starts)))


def _timestamp(element: Element) -> int:
    return int(datetime.fromisoformat(element.text).timestamp())


def _hourly_weather(
    forecast: Element, periods_by_layout: dict[str, Periods], hours: range
) -> Hours:
    def series(tag: str, kind: str) -> list[tuple[int, int | None, float]]:
        element = forecast.find(f"{tag}[@type='{kind}']")
        if element is None:
            return []
        periods = periods_by_layout[element.get("time-layout")]
        # A place outside the US, or too far ahead, has empty values.
        return [
            (start, end, float(value.text))
            for (start, end), value in zip(periods, element.iter("value"))
            if value.text
        ]

    wind = _hold_until_the_next(series("wind-speed", "sustained"))
    gust = _hold_until_the_next(series("wind-speed", "gust"))
    # It includes the water of the snow. That never changes the risk, because
    # the snow itself always scores the same or higher.
    rain = _split_evenly(series("precipitation", "liquid"))
    snow = _split_evenly(series("precipitation", "snow"))
    return {
        hour: HourlyWeather(
            wind_mph=_to_mph(wind.get(hour)),
            gust_mph=_to_mph(gust.get(hour)),
            rain_in=rain.get(hour),
            snow_in=snow.get(hour),
        )
        for hour in hours
    }


def _hold_until_the_next(series: list[tuple[int, int | None, float]]) -> ValuesByHour:
    values: ValuesByHour = {}
    for start, _, value in reversed(series):
        for hour in range(MAX_HOURS_BETWEEN_WINDS):
            if (timestamp := start + hour * HOUR) in values:
                break
            values[timestamp] = value
    if series:
        first_start, _, first_value = series[0]
        for hour in range(1, HOURS_BEFORE_FIRST_WIND + 1):
            values[first_start - hour * HOUR] = first_value
    return values


def _split_evenly(series: list[tuple[int, int | None, float]]) -> ValuesByHour:
    """Each hour's share of the totals, by the end of the hour, as HourlyWeather needs."""
    return {
        hour_end: round(total / ((end - start) / HOUR), 3)
        for start, end, total in series
        for hour_end in range(start + HOUR, end + 1, HOUR)
    }


def _to_mph(knots: float | None) -> float | None:
    return None if knots is None else round(knots * MPH_PER_KNOT, 1)
