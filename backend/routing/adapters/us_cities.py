"""US cities from a list that comes with the app, so there is nothing to wait for.

They are the ones with more than 500 people, from GeoNames (geonames.org,
CC BY 4.0), biggest first. scripts/build_us_cities.py makes the file.
"""

import csv
from pathlib import Path

from rapidfuzz import fuzz, process

from .base import Place

CITIES_FILE = Path(__file__).with_name("us_cities.csv")
MAX_RESULTS = 10
MIN_SIMILARITY = 80  # out of 100. About one wrong letter in a short name.


def _simplify(text: str) -> str:
    text = text.lower().replace(",", " ").replace(".", "")
    return " ".join("st" if word == "saint" else word for word in text.split())


def _load_places() -> list[Place]:
    with CITIES_FILE.open(encoding="utf-8", newline="") as file:
        return [
            {
                "label": f"{city['name']}, {city['state']}",
                "detail": "",
                "lat": float(city["latitude"]),
                "lon": float(city["longitude"]),
                "timezone": city["timezone"],
            }
            for city in csv.DictReader(file)
        ]


def _load_searchable_names() -> list[tuple[str, int]]:
    """Such as "denver colorado" and "denver co", with the position of the city."""
    with CITIES_FILE.open(encoding="utf-8", newline="") as file:
        return [
            (_simplify(f"{city['name']} {state}"), position)
            for position, city in enumerate(csv.DictReader(file))
            for state in (city["state"], city["state_code"])
        ]


# Loaded when the server starts, so that the first search does not wait for it.
PLACES = _load_places()
SEARCHABLE_NAMES = _load_searchable_names()


class UsCitiesByName:
    """Cities whose name starts with the text. The state can follow the name."""

    def search(self, query: str) -> list[Place]:
        text = _simplify(query)
        matches = [(name, city) for name, city in SEARCHABLE_NAMES if name.startswith(text)]
        # "wall" is first the town of Wall, and then bigger cities such as Walla Walla.
        matches.sort(key=lambda match: not match[0].startswith(f"{text} "))
        # Both names of a city can match. This keeps the first, and the order.
        cities = list(dict.fromkeys(city for _, city in matches))
        return [PLACES[city] for city in cities[:MAX_RESULTS]]


class SimilarUsCities:
    """Cities whose name looks like the text, for when it has typos."""

    def search(self, query: str) -> list[Place]:
        text = _simplify(query)
        similarity_by_city: dict[int, float] = {}
        # The user may still be typing, so compare with the start of each name.
        # One more letter finds the names where the user missed one.
        for length in (len(text), len(text) + 1):
            starts = [name[:length] for name, _ in SEARCHABLE_NAMES]
            matches = process.extract(
                text, starts, scorer=fuzz.ratio, score_cutoff=MIN_SIMILARITY, limit=None
            )
            for _, similarity, index in matches:
                _, city = SEARCHABLE_NAMES[index]
                similarity_by_city[city] = max(similarity, similarity_by_city.get(city, 0))

        # Among equals, the biggest city goes first, as in the list.
        most_similar = sorted(
            similarity_by_city, key=lambda city: (-similarity_by_city[city], city)
        )
        return [PLACES[city] for city in most_similar[:MAX_RESULTS]]
