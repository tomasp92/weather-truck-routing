"""Rebuilds routing/adapters/us_cities.csv, the list of US cities to search.

    pip install geonamescache==3.0.2
    python scripts/build_us_cities.py

The library is big (180 MB) and only needed here, so it is not a requirement.
"""

import csv
from pathlib import Path

from geonamescache import GeonamesCache

CITIES_FILE = Path(__file__).parents[1] / "routing" / "adapters" / "us_cities.csv"
MIN_POPULATION = 500
COLUMNS = ("name", "state_code", "state", "latitude", "longitude", "timezone", "population")


def main() -> None:
    geonames = GeonamesCache(min_city_population=MIN_POPULATION)
    states = geonames.get_us_states()
    us_cities = [
        city
        for city in geonames.get_cities().values()
        if city["countrycode"] == "US" and city["admin1code"] in states
    ]
    us_cities.sort(key=lambda city: (-city["population"], city["geonameid"]))

    with CITIES_FILE.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(COLUMNS)
        for city in us_cities:
            writer.writerow(
                (
                    city["name"],
                    city["admin1code"],
                    states[city["admin1code"]]["name"],
                    round(city["latitude"], 5),
                    round(city["longitude"], 5),
                    city["timezone"],
                    city["population"],
                )
            )
    print(f"{len(us_cities)} cities in {CITIES_FILE.name}")


if __name__ == "__main__":
    main()
