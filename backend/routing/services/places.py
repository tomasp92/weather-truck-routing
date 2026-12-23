"""Place search, cached."""

from django.core.cache import cache

from routing import adapters
from routing.adapters.base import Place
from routing.exceptions import UpstreamError

CACHE_SECONDS = 24 * 3600


def search_places(query: str) -> list[Place]:
    query = " ".join(query.lower().split())
    key = "geocode:" + query.encode().hex()
    if (cached := cache.get(key)) is not None:
        return cached

    failure: UpstreamError | None = None
    places: list[Place] = []
    for provider in adapters.PLACE_PROVIDERS:
        try:
            places = provider.search(query)
        except UpstreamError as error:
            failure = error
        if places:
            break

    if failure is None:
        cache.set(key, places, CACHE_SECONDS)
    elif not places:
        raise failure
    return places
