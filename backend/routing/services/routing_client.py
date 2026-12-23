"""Finds three alternative routes using free, keyless routing services.

Valhalla is tried first because it has a truck profile, but its public server
rejects trips over 932 miles in a straight line. OSRM has no such limit but only
knows cars. All routes of a plan come from the same provider, so their
travel times are comparable.
"""

import hashlib
from bisect import bisect_left
from collections.abc import Callable
from dataclasses import dataclass

from django.core.cache import cache

from routing.exceptions import NoRouteFound, UpstreamError

from .geo import (
    Point,
    cumulative_miles,
    decode_polyline,
    haversine,
    interpolate,
    offset_midpoint,
    simplify,
)
from .http import request_json

VALHALLA_URL = "https://valhalla1.openstreetmap.de/route"
OSRM_URL = "https://router.project-osrm.org/route/v1/driving/"

# The public server's limit is 1,500 km (932 miles) along the stops. Trips close
# to it leave no room for detours, so they go straight to OSRM.
VALHALLA_MAX_MILES = 880

ROUTE_COUNT = 3
CACHE_SECONDS = 24 * 3600
METERS_PER_MILE = 1609.344

# Used when the provider returns fewer than three routes: ask again through a
# point beside the direct line, at these fractions of the trip's length.
DETOUR_RATIOS = (0.12, -0.12, 0.22, -0.22)
MAX_DETOUR_FACTOR = 1.6
SAME_ROAD_MILES = 2
MIN_DIFFERENT_SHARE = 0.15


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


def fetch_valhalla(stops: list[Point], alternatives: int) -> list[Route]:
    locations = [{"lat": lat, "lon": lon} for lat, lon in stops]
    for via in locations[1:-1]:
        # Snap detour points to main roads and drive past them without a U-turn.
        via |= {"type": "through", "search_filter": {"min_road_class": "primary"}, "radius": 5000}
    body = {"locations": locations, "costing": "truck", "units": "miles"}
    if alternatives:
        body["alternates"] = alternatives

    status, data = request_json("POST", VALHALLA_URL, service="routing", attempts=2, json=body)
    if status != 200:
        return []
    trips = [data["trip"], *(a["trip"] for a in data.get("alternates", []))]
    routes = []
    for trip in trips:
        points = [p for leg in trip["legs"] for p in decode_polyline(leg["shape"])]
        segments = [(m["length"], m["time"]) for leg in trip["legs"] for m in leg["maneuvers"]]
        routes.append(build_route(points, segments, "Valhalla (truck)"))
    return routes


def fetch_osrm(stops: list[Point], alternatives: int) -> list[Route]:
    path = ";".join(f"{lon:.5f},{lat:.5f}" for lat, lon in stops)
    params = {
        "overview": "full",
        "geometries": "geojson",
        "annotations": "duration,distance",
        "alternatives": alternatives or "false",
        "continue_straight": "true",
    }
    status, data = request_json(
        "GET", OSRM_URL + path, service="routing", attempts=2, params=params
    )
    if status != 200 or data.get("code") != "Ok":
        return []
    routes = []
    for item in data["routes"]:
        points = [(lat, lon) for lon, lat in item["geometry"]["coordinates"]]
        segments = [
            (meters / METERS_PER_MILE, seconds)
            for leg in item["legs"]
            for meters, seconds in zip(
                leg["annotation"]["distance"], leg["annotation"]["duration"]
            )
        ]
        routes.append(build_route(points, segments, "OSRM (car)"))
    return routes


def is_different(route: Route, other: Route) -> bool:
    """True if a meaningful share of `route` runs away from `other`."""
    samples = 60
    others = [other.position_at(other.miles * i / 400) for i in range(401)]
    # Spacing between the points above, so that gaps don't count as distance.
    reach = SAME_ROAD_MILES + other.miles / 800
    away = sum(
        min(haversine(route.position_at(route.miles * i / samples), p) for p in others) > reach
        for i in range(samples + 1)
    )
    return away / (samples + 1) >= MIN_DIFFERENT_SHARE


def _three_routes(fetch: Callable, origin: Point, destination: Point) -> list[Route]:
    routes = fetch([origin, destination], ROUTE_COUNT - 1)[:ROUTE_COUNT]
    if not routes:
        return []
    for ratio in DETOUR_RATIOS:
        if len(routes) == ROUTE_COUNT:
            break
        via = offset_midpoint(origin, destination, ratio)
        for candidate in fetch([origin, via, destination], 0):
            if candidate.duration_s <= routes[0].duration_s * MAX_DETOUR_FACTOR and all(
                is_different(candidate, route) for route in routes
            ):
                routes.append(candidate)
    return routes


def get_routes(origin: Point, destination: Point) -> list[Route]:
    """Up to three different routes, fastest first."""
    raw_key = f"{origin[0]:.4f},{origin[1]:.4f};{destination[0]:.4f},{destination[1]:.4f}"
    key = "routes:" + hashlib.sha1(raw_key.encode()).hexdigest()
    if cached := cache.get(key):
        return cached

    best: list[Route] = []
    failure: UpstreamError | None = None
    fits_valhalla = haversine(origin, destination) <= VALHALLA_MAX_MILES
    for fetch in (fetch_valhalla, fetch_osrm) if fits_valhalla else (fetch_osrm,):
        try:
            routes = _three_routes(fetch, origin, destination)
        except UpstreamError as error:
            failure = error
            continue
        if len(routes) > len(best):
            best = routes
        if len(best) == ROUTE_COUNT:
            break
    if not best:
        raise failure or NoRouteFound()

    best.sort(key=lambda route: route.duration_s)
    cache.set(key, best, CACHE_SECONDS)
    return best
