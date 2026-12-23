"""Finds three alternative routes.

All routes of a plan come from the same provider, so their travel times are
comparable.
"""

import hashlib
import logging

from django.core.cache import cache

from routing import adapters
from routing.adapters.base import RoutingProvider
from routing.exceptions import NoRouteFound, UpstreamError

from .geo import Point, miles_between, offset_midpoint
from .route import Route

logger = logging.getLogger(__name__)

ROUTE_COUNT = 3
CACHE_SECONDS = 24 * 3600
# After a failure the routes may be fewer, or by car. Soon there may be better ones.
CACHE_SECONDS_AFTER_FAILURE = 5 * 60

# Used when the provider returns fewer than three routes: ask again through a
# point beside the direct line, at these fractions of the trip's length.
DETOUR_RATIOS = (0.12, -0.12, 0.22, -0.22)
MAX_DETOUR_FACTOR = 1.6
SAME_ROAD_MILES = 2
MIN_DIFFERENT_SHARE = 0.15
# How finely two routes are compared. The other one needs more points, because
# the distance is measured to the nearest of them.
SPACES_ON_ROUTE = 60
SPACES_ON_OTHER_ROUTE = 400


def is_different(route: Route, other: Route) -> bool:
    """True if a meaningful share of `route` runs away from `other`."""
    route_points = _evenly_spaced_points(route, SPACES_ON_ROUTE)
    other_points = _evenly_spaced_points(other, SPACES_ON_OTHER_ROUTE)
    # A point on the same road can be up to half a space from the nearest one.
    half_a_space = other.miles / SPACES_ON_OTHER_ROUTE / 2
    max_miles_on_same_road = SAME_ROAD_MILES + half_a_space

    points_away = sum(
        min(miles_between(point, other_point) for other_point in other_points)
        > max_miles_on_same_road
        for point in route_points
    )
    return points_away / len(route_points) >= MIN_DIFFERENT_SHARE


def _evenly_spaced_points(route: Route, spaces: int) -> list[Point]:
    """The start, the end, and the points that split the route in equal parts."""
    return [route.position_at(route.miles * i / spaces) for i in range(spaces + 1)]


def _three_routes(
    provider: RoutingProvider, origin: Point, destination: Point
) -> tuple[list[Route], bool]:
    """Up to three different routes from one provider, and whether a detour failed.

    Raises UpstreamError only if there is no route to show: a detour that fails
    must not throw away the routes already found.
    """
    routes = provider.fetch_routes([origin, destination], ROUTE_COUNT - 1)[:ROUTE_COUNT]
    if not routes:
        return [], False
    detour_failed = False
    for ratio in DETOUR_RATIOS:
        if len(routes) == ROUTE_COUNT:
            break
        via = offset_midpoint(origin, destination, ratio)
        try:
            candidates = provider.fetch_routes([origin, via, destination], 0)
        except UpstreamError:
            logger.warning("%s failed on a detour, keeping %s routes", provider.name, len(routes))
            detour_failed = True
            break
        for candidate in candidates:
            if candidate.duration_s <= routes[0].duration_s * MAX_DETOUR_FACTOR and all(
                is_different(candidate, route) for route in routes
            ):
                routes.append(candidate)
    return routes, detour_failed


def get_routes(origin: Point, destination: Point) -> list[Route]:
    """Up to three different routes, fastest first."""
    raw_key = f"{origin[0]:.4f},{origin[1]:.4f};{destination[0]:.4f},{destination[1]:.4f}"
    key = "routes:" + hashlib.sha1(raw_key.encode()).hexdigest()
    if cached := cache.get(key):
        return cached

    best: list[Route] = []
    failure: UpstreamError | None = None
    any_failure = False
    trip_miles = miles_between(origin, destination)
    for provider in adapters.ROUTING_PROVIDERS:
        if provider.max_miles is not None and trip_miles > provider.max_miles:
            continue
        try:
            routes, detour_failed = _three_routes(provider, origin, destination)
        except UpstreamError as error:
            logger.warning("%s is down, trying the next provider", provider.name)
            failure, any_failure = error, True
            continue
        any_failure = any_failure or detour_failed
        if len(routes) > len(best):
            best = routes
        if len(best) == ROUTE_COUNT:
            break
    if not best:
        raise failure or NoRouteFound()

    best.sort(key=lambda route: route.duration_s)
    cache.set(key, best, CACHE_SECONDS_AFTER_FAILURE if any_failure else CACHE_SECONDS)
    return best
