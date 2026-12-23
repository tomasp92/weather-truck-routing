"""US cities whose name looks like the text, even if it has typos or the state.

It searches a list that comes with the app: 17,000 cities with more than 1,000
people, from GeoNames (geonames.org, CC BY 4.0), biggest first.
"""

import csv
from functools import cached_property
from pathlib import Path

from rapidfuzz import fuzz, process

from .base import Place

CITIES_FILE = Path(__file__).with_name("us_cities.csv")
MAX_RESULTS = 10
MIN_SIMILARITY = 80  # out of 100. About one wrong letter in a short name.


class SimilarUsCities:
    def search(self, query: str) -> list[Place]:
        text = _simplify(query)
        similarity_by_city: dict[int, float] = {}
        # The user may still be typing, so compare with the start of each name.
        # One more letter finds the names where the user missed one.
        for length in (len(text), len(text) + 1):
            starts = [name[:length] for name, _ in self._searchable_names]
            matches = process.extract(
                text, starts, scorer=fuzz.ratio, score_cutoff=MIN_SIMILARITY, limit=None
            )
            for _, similarity, index in matches:
                _, city = self._searchable_names[index]
                similarity_by_city[city] = max(similarity, similarity_by_city.get(city, 0))

        # Among equals, the biggest city goes first, as in the file.
        most_similar = sorted(
            similarity_by_city, key=lambda city: (-similarity_by_city[city], city)
        )
        return [self._place(self._cities[city]) for city in most_similar[:MAX_RESULTS]]

    @cached_property
    def _cities(self) -> list[dict[str, str]]:
        with CITIES_FILE.open(encoding="utf-8", newline="") as file:
            return list(csv.DictReader(file))

    @cached_property
    def _searchable_names(self) -> list[tuple[str, int]]:
        """Such as "denver colorado" and "denver co", with the position of the city."""
        return [
            (_simplify(f"{city['name']} {state}"), position)
            for position, city in enumerate(self._cities)
            for state in (city["state"], city["state_code"])
        ]

    def _place(self, city: dict[str, str]) -> Place:
        return {
            "label": f"{city['name']}, {city['state']}",
            "detail": "",
            "lat": float(city["latitude"]),
            "lon": float(city["longitude"]),
            "timezone": city["timezone"],
        }


def _simplify(text: str) -> str:
    text = text.lower().replace(",", " ").replace(".", "")
    return " ".join("st" if word == "saint" else word for word in text.split())
