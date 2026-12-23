"""US place search with Open-Meteo's geocoding API. Free, no key."""

from routing.exceptions import UpstreamError

from .base import Place
from .http import request_json

URL = "https://geocoding-api.open-meteo.com/v1/search"


class OpenMeteoPlaces:
    def search(self, query: str) -> list[Place]:
        params = {"name": query, "count": 10, "countryCode": "US", "language": "en"}
        status, data = request_json("GET", URL, service="place search", timeout=10, params=params)
        if status != 200:
            raise UpstreamError("The place search failed. Please try again.")
        return [self._place(r) for r in data.get("results", []) if self._is_town(r)]

    def _is_town(self, result: dict) -> bool:
        # The API also returns airports, parks, etc.
        return result.get("feature_code", "").startswith("PPL") and bool(result.get("timezone"))

    def _place(self, result: dict) -> Place:
        return {
            "label": ", ".join(filter(None, (result["name"], result.get("admin1")))),
            "detail": result.get("admin2", ""),
            "lat": result["latitude"],
            "lon": result["longitude"],
            "timezone": result["timezone"],
        }
