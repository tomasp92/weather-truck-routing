"""A drivable route, whichever provider it came from."""

from bisect import bisect_left
from dataclasses import dataclass

from .geo import Point, cumulative_miles, interpolate, simplify


@dataclass(frozen=True)
class Route:
    """A drivable route plus what is needed to locate any mile in space and time."""

    points: list[Point]
    point_miles: list[float]
    time_miles: list[float]
    time_seconds: list[float]
    provider: str

    @property
    def miles(self) -> float:
        return self.point_miles[-1]

    @property
    def duration_s(self) -> float:
        return self.time_seconds[-1]

    def position_at(self, mile: float) -> Point:
        i = min(max(bisect_left(self.point_miles, mile), 1), len(self.points) - 1)
        (lat1, lon1), (lat2, lon2) = self.points[i - 1], self.points[i]
        start, end = self.point_miles[i - 1], self.point_miles[i]
        ratio = min(max((mile - start) / (end - start), 0), 1) if end > start else 0
        return (lat1 + (lat2 - lat1) * ratio, lon1 + (lon2 - lon1) * ratio)

    def seconds_at(self, mile: float) -> float:
        return interpolate(mile, self.time_miles, self.time_seconds)


def build_route(
    points: list[Point], segments: list[tuple[float, float]], provider: str
) -> Route:
    """`segments` are the (miles, seconds) of each stretch, in driving order."""
    time_miles, time_seconds = [0.0], [0.0]
    for miles, seconds in segments:
        time_miles.append(time_miles[-1] + miles)
        time_seconds.append(time_seconds[-1] + seconds)

    points = simplify(points, tolerance=0.0015)
    miles = cumulative_miles(points)
    # Simplifying cuts corners, so stretch back to the length the provider gave.
    scale = time_miles[-1] / miles[-1] if miles[-1] else 1
    return Route(points, [m * scale for m in miles], time_miles, time_seconds, provider)
