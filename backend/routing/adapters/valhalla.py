"""Truck routes from Valhalla's public server. Free, no key."""

from routing.services.geo import Point, decode_polyline
from routing.services.route import Route, build_route

from .http import request_json

URL = "https://valhalla1.openstreetmap.de/route"
MIN_SECONDS_BETWEEN_REQUESTS = 1  # its terms of use allow one request per second


class Valhalla:
    name = "Valhalla (truck)"
    # The server's limit is 1,500 km (932 miles) along the stops. This leaves
    # room for detours.
    max_miles = 880

    def fetch_routes(self, stops: list[Point], alternatives: int) -> list[Route]:
        body = {"locations": self._locations(stops), "costing": "truck", "units": "miles"}
        if alternatives:
            body["alternates"] = alternatives

        status, data = request_json(
            "POST",
            URL,
            service="routing",
            attempts=2,
            min_seconds_between_requests=MIN_SECONDS_BETWEEN_REQUESTS,
            json=body,
        )
        if status != 200:
            return []
        trips = [data["trip"], *(a["trip"] for a in data.get("alternates", []))]
        return [self._route(trip) for trip in trips]

    def _locations(self, stops: list[Point]) -> list[dict]:
        locations = [{"lat": lat, "lon": lon} for lat, lon in stops]
        for via in locations[1:-1]:
            # Snap detour points to main roads and drive past them without a U-turn.
            via |= {
                "type": "through",
                "search_filter": {"min_road_class": "primary"},
                "radius": 5000,
            }
        return locations

    def _route(self, trip: dict) -> Route:
        points = [p for leg in trip["legs"] for p in decode_polyline(leg["shape"])]
        segments = [(m["length"], m["time"]) for leg in trip["legs"] for m in leg["maneuvers"]]
        return build_route(points, segments, self.name)
