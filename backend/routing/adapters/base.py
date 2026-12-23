"""What the app expects from its external providers, in the app's own terms."""

from dataclasses import dataclass
from datetime import date
from typing import Protocol, TypedDict

from routing.services.geo import Point
from routing.services.route import Route


class Place(TypedDict):
    label: str
    detail: str
    lat: float
    lon: float
    timezone: str


@dataclass(frozen=True)
class HourlyWeather:
    """Wind at the hour. Rain and snow are totals of the hour that ends then.

    A value is None when the provider has no forecast for it.
    """

    wind_mph: float | None
    gust_mph: float | None
    rain_in: float | None
    snow_in: float | None


# Epoch second of each hour -> its weather.
Hours = dict[int, HourlyWeather]


class RoutingProvider(Protocol):
    name: str  # shown to the user
    max_miles: float | None  # longest straight-line trip it accepts

    def fetch_routes(self, stops: list[Point], alternatives: int) -> list[Route]:
        """The best route through `stops` and up to `alternatives` more.

        Empty if there is none. Raises UpstreamError if the provider fails.
        """
        ...


class WeatherProvider(Protocol):
    name: str  # shown to the user
    batch_size: int  # most points it accepts per request
    max_parallel_requests: int
    points_per_minute: int | None  # its rate limit, if it has published one

    def fetch_hours(self, points: list[Point], start: date, end: date) -> list[Hours]:
        """Every hour from `start` to `end` (UTC days, inclusive), per point.

        Raises UpstreamError if the provider fails.
        """
        ...


class PlaceProvider(Protocol):
    def search(self, query: str) -> list[Place]:
        """US cities and towns that match. Raises UpstreamError on failure."""
        ...
