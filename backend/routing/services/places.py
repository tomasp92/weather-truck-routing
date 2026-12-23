"""Place search, cached."""

from django.core.cache import cache

from routing import adapters
from routing.adapters.base import Place

CACHE_SECONDS = 24 * 3600


def search_places(query: str) -> list[Place]:
    query = " ".join(query.lower().split())
    key = "geocode:" + query.encode().hex()
    if (cached := cache.get(key)) is not None:
        return cached
    places = adapters.PLACE_PROVIDER.search(query)
    cache.set(key, places, CACHE_SECONDS)
    return places
