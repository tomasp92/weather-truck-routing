"""US place search with Open-Meteo's free geocoding API."""

from django.core.cache import cache

from routing.exceptions import UpstreamError

from .http import request_json

URL = "https://geocoding-api.open-meteo.com/v1/search"
CACHE_SECONDS = 24 * 3600


def search_places(query: str) -> list[dict]:
    query = " ".join(query.lower().split())
    key = "geocode:" + query.encode().hex()
    if (cached := cache.get(key)) is not None:
        return cached

    params = {"name": query, "count": 10, "countryCode": "US", "language": "en"}
    status, data = request_json("GET", URL, service="place search", timeout=10, params=params)
    if status != 200:
        raise UpstreamError("The place search failed. Please try again.")
    places = [
        {
            "label": ", ".join(filter(None, (r["name"], r.get("admin1")))),
            "detail": r.get("admin2", ""),
            "lat": r["latitude"],
            "lon": r["longitude"],
            "timezone": r["timezone"],
        }
        for r in data.get("results", [])
        # Populated places only: the API also returns airports, parks, etc.
        if r.get("feature_code", "").startswith("PPL") and r.get("timezone")
    ]
    cache.set(key, places, CACHE_SECONDS)
    return places
