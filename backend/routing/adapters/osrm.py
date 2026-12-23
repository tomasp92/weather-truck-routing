"""Car routes from OSRM's public server. Free, no key, no distance limit."""

from routing.services.geo import Point, decode_polyline
from routing.services.route import Route, build_route

from .http import request_json

URL = "https://router.project-osrm.org/route/v1/driving/"
MIN_SECONDS_BETWEEN_REQUESTS = 1  # a shared demo server, so one request per second at most
METERS_PER_MILE = 1609.344


class Osrm:
    name = "OSRM (car)"
    max_miles = None

    def fetch_routes(self, stops: list[Point], alternatives: int) -> list[Route]:
        path = ";".join(f"{lon:.5f},{lat:.5f}" for lat, lon in stops)
        params = {
            "overview": "full",
            "geometries": "polyline6",  # half the size of GeoJSON
            "annotations": "duration,distance",
            "alternatives": alternatives or "false",
            "continue_straight": "true",
        }
        status, data = request_json(
            "GET",
            URL + path,
            service="routing",
            attempts=2,
            min_seconds_between_requests=MIN_SECONDS_BETWEEN_REQUESTS,
            params=params,
        )
        if status != 200 or data.get("code") != "Ok":
            return []
        return [self._route(item) for item in data["routes"]]

    def _route(self, item: dict) -> Route:
        points = decode_polyline(item["geometry"])
        annotations = [leg["annotation"] for leg in item["legs"]]
        segments = [
            (meters / METERS_PER_MILE, seconds)
            for a in annotations
            for meters, seconds in zip(a["distance"], a["duration"])
        ]
        return build_route(points, segments, self.name)
