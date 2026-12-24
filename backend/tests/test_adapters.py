"""Each adapter turns its provider's format into the app's own."""

from datetime import UTC, date, datetime

import pytest
import requests

from routing.adapters.http import request_json, session
from routing.adapters.national_weather_service import NationalWeatherService
from routing.adapters.open_meteo_places import OpenMeteoPlaces
from routing.adapters.open_meteo_weather import OpenMeteoWeather
from routing.adapters.osrm import Osrm
from routing.adapters.us_cities import SimilarUsCities, UsCitiesByName
from routing.adapters.valhalla import Valhalla
from routing.exceptions import UpstreamError

A, VIA, B = (40.0, -100.0), (40.0, -99.0), (40.0, -98.0)


class FakeResponse:
    def __init__(self, status, body=None):
        self.status_code, self._body = status, body

    def json(self):
        return self._body


@pytest.fixture
def answer(monkeypatch):
    """Sets the provider's answer. Returns the list of requests it received."""

    def set_answer(status, body=None):
        calls = []

        def fake(method, url, **kwargs):
            calls.append({"method": method, "url": url, **kwargs})
            return FakeResponse(status, body)

        monkeypatch.setattr(session, "request", fake)
        return calls

    return set_answer


# --- HTTP -------------------------------------------------------------------


def test_retries_and_then_succeeds(monkeypatch):
    answers = [FakeResponse(503), requests.ConnectionError(), FakeResponse(200, {"ok": 1})]

    def fake(*args, **kwargs):
        answer = answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer

    monkeypatch.setattr(session, "request", fake)
    assert request_json("GET", "http://x", service="test") == (200, {"ok": 1})


def test_gives_up_with_a_clear_error(monkeypatch):
    monkeypatch.setattr(session, "request", lambda *a, **k: FakeResponse(429))
    with pytest.raises(UpstreamError, match="weather"):
        request_json("GET", "http://x", service="weather")


def test_failures_are_logged_without_the_places(answer, caplog):
    answer(503)
    with pytest.raises(UpstreamError):
        Osrm().fetch_routes([A, B], 0)
    first = caplog.messages[0]
    assert first == "router.project-osrm.org failed: status 503 (attempt 1 of 2)"
    assert "40.0" not in caplog.text


def test_requests_to_a_limited_host_are_spaced(answer, monkeypatch):
    clock, waits = [100.0], []
    monkeypatch.setattr("routing.adapters.http.time.monotonic", lambda: clock[0])
    monkeypatch.setattr("routing.adapters.http.time.sleep", waits.append)
    answer(200, {})
    request_json("GET", "http://limited", service="test", min_seconds_between_requests=1)
    clock[0] += 0.4
    request_json("GET", "http://limited", service="test", min_seconds_between_requests=1)
    request_json("GET", "http://another", service="test")
    assert waits == [pytest.approx(0.6)]


# --- Valhalla ---------------------------------------------------------------


def encode(points):
    """The opposite of decode_polyline, with 6 decimals."""
    text, previous = "", (0, 0)
    for point in points:
        current = tuple(round(value * 1e6) for value in point)
        for now, before in zip(current, previous):
            value = (now - before) << 1
            value = ~value if value < 0 else value
            while value >= 0x20:
                text += chr((0x20 | (value & 0x1F)) + 63)
                value >>= 5
            text += chr(value + 63)
        previous = current
    return text


def valhalla_trip(seconds):
    maneuvers = [{"length": 60, "time": seconds}, {"length": 45, "time": seconds}]
    return {"legs": [{"shape": encode([A, VIA, B]), "maneuvers": maneuvers}]}


def test_valhalla_routes(answer):
    calls = answer(
        200, {"trip": valhalla_trip(3600), "alternates": [{"trip": valhalla_trip(4000)}]}
    )
    routes = Valhalla().fetch_routes([A, B], 2)
    assert [r.duration_s for r in routes] == [7200, 8000]
    assert routes[0].miles == pytest.approx(105)
    assert routes[0].position_at(105) == pytest.approx(B)
    assert routes[0].provider == "Valhalla (truck)"
    assert calls[0]["json"]["costing"] == "truck"
    assert calls[0]["json"]["alternates"] == 2


def test_valhalla_drives_through_detour_points(answer):
    calls = answer(200, {"trip": valhalla_trip(3600)})
    Valhalla().fetch_routes([A, VIA, B], 0)
    types = [location.get("type") for location in calls[0]["json"]["locations"]]
    assert types == [None, "through", None]


def test_valhalla_without_a_route(answer):
    answer(400, {"error": "No path could be found for input"})
    assert Valhalla().fetch_routes([A, B], 2) == []


# --- OSRM -------------------------------------------------------------------


def test_osrm_routes(answer):
    route = {
        "geometry": encode([A, VIA, B]),
        "legs": [{"annotation": {"distance": [80467.2, 80467.2], "duration": [3600, 7200]}}],
    }
    calls = answer(200, {"code": "Ok", "routes": [route]})
    (result,) = Osrm().fetch_routes([A, B], 2)
    assert result.miles == pytest.approx(100)
    assert result.seconds_at(50) == pytest.approx(3600)
    assert result.position_at(100) == pytest.approx(B)
    # OSRM wants the longitude first.
    assert calls[0]["url"].endswith("-100.00000,40.00000;-98.00000,40.00000")


def test_osrm_without_a_route(answer):
    answer(200, {"code": "NoRoute"})
    assert Osrm().fetch_routes([A, B], 2) == []


# --- Open-Meteo weather -----------------------------------------------------

DAY = date(2026, 12, 24)


def hourly(**changes):
    values = {
        "time": [0],
        "wind_speed_10m": [20],
        "wind_gusts_10m": [30],
        "rain": [0.1],
        "showers": [0.05],
        "snowfall": [0.2],
    }
    return {"hourly": values | changes}


def test_weather_units_and_values(answer):
    calls = answer(200, [hourly(), hourly(wind_speed_10m=[25])])
    first, second = OpenMeteoWeather().fetch_hours([A, B], DAY, DAY)
    assert (first[0].wind_mph, first[0].gust_mph, first[0].snow_in) == (20, 30, 0.2)
    assert first[0].rain_in == pytest.approx(0.15)  # includes the showers
    assert second[0].wind_mph == 25
    assert calls[0]["params"]["latitude"] == "40.0,40.0"
    assert calls[0]["params"]["wind_speed_unit"] == "mph"
    assert calls[0]["params"]["precipitation_unit"] == "inch"


def test_weather_of_a_single_point_and_missing_values(answer):
    answer(200, hourly(rain=[None], showers=[None]))
    (hours,) = OpenMeteoWeather().fetch_hours([A], DAY, DAY)
    assert hours[0].rain_in is None


def test_weather_rejected(answer):
    answer(400, {"error": True})
    with pytest.raises(UpstreamError):
        OpenMeteoWeather().fetch_hours([A], DAY, DAY)


# --- National Weather Service -----------------------------------------------


def nws_grid(**changes):
    def series(*values):
        return {"values": [{"validTime": period, "value": value} for period, value in values]}

    midnight, six = "2026-12-24T00:00:00+00:00", "2026-12-24T06:00:00+00:00"
    grid = {
        "windSpeed": series((f"{midnight}/PT2H", 16.09344), (f"{six}/P1DT1H", 32.18688)),
        "windGust": series((f"{midnight}/PT2H", 48.28032)),
        "quantitativePrecipitation": series((f"{midnight}/PT6H", 15.24)),
        "snowfallAmount": series((f"{midnight}/PT6H", 152.4)),
    }
    return {"properties": grid | changes}


@pytest.fixture
def nws(monkeypatch):
    """Answers the grid of a place, and then its forecast. Returns the URLs asked for."""
    urls = []

    def fake(method, url, **kwargs):
        urls.append(url)
        if "/points/" in url:
            return FakeResponse(200, {"properties": {"forecastGridData": "https://nws/grid"}})
        return FakeResponse(200, nws_grid())

    monkeypatch.setattr(session, "request", fake)
    return urls


def test_nws_units_and_periods(nws):
    (hours,) = NationalWeatherService().fetch_hours([A], DAY, DAY)
    midnight = int(datetime(2026, 12, 24, tzinfo=UTC).timestamp())

    def at(hour):
        return hours[midnight + hour * 3600]

    assert len(hours) == 24
    assert (at(0).wind_mph, at(0).gust_mph) == (10, 30)
    assert at(2).wind_mph is None  # between two periods
    assert at(23).wind_mph == 20  # the period lasts a day and an hour

    # 0.6 in of rain and 6 in of snow in six hours, by the end of each hour.
    assert at(0).rain_in is None
    assert (at(1).rain_in, at(1).snow_in) == (0.1, 1)
    assert (at(6).rain_in, at(6).snow_in) == (0.1, 1)
    assert at(7).rain_in is None


def test_nws_remembers_the_grid_of_each_place(nws):
    for _ in range(2):
        NationalWeatherService().fetch_hours([A], DAY, DAY)
    assert nws == ["https://api.weather.gov/points/40,-100", "https://nws/grid", "https://nws/grid"]


def test_nws_has_no_forecast_outside_the_us(answer):
    answer(404, {"title": "Data Unavailable For Requested Point"})
    assert NationalWeatherService().fetch_hours([A], DAY, DAY) == [{}]


# --- Open-Meteo places ------------------------------------------------------


def test_geocoding_keeps_only_populated_places(monkeypatch):
    base = {"latitude": 41.85, "longitude": -87.65, "timezone": "America/Chicago"}
    results = [
        base | {"name": "Chicago", "admin1": "Illinois", "feature_code": "PPLA2"},
        base | {"name": "Chicago Airport", "admin1": "Illinois", "feature_code": "AIRP"},
    ]
    monkeypatch.setattr(session, "request", lambda *a, **k: FakeResponse(200, {"results": results}))
    assert [p["label"] for p in OpenMeteoPlaces().search("chicago")] == ["Chicago, Illinois"]


# --- US cities --------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "city"),
    [
        ("denver colo", "Denver, Colorado"),  # still typing the state
        ("dallas, tx", "Dallas, Texas"),
        ("denvr", "Denver, Colorado"),  # a missing letter
        ("chicgo ill", "Chicago, Illinois"),
        ("springfeild mo", "Springfield, Missouri"),  # two letters swapped
        ("saint louis", "St. Louis, Missouri"),
    ],
)
def test_similar_cities_forgive_typos_and_accept_the_state(text, city):
    assert SimilarUsCities().search(text)[0]["label"] == city


@pytest.mark.parametrize(
    ("text", "city"),
    [
        ("chi", "Chicago, Illinois"),  # the biggest one first
        ("Denver, CO", "Denver, Colorado"),
        ("saint louis", "St. Louis, Missouri"),
        ("wall", "Wall, South Dakota"),  # before Walla Walla, which is bigger
    ],
)
def test_cities_by_name(text, city):
    assert UsCitiesByName().search(text)[0]["label"] == city


def test_a_city_appears_once_even_if_both_names_match():
    labels = [place["label"] for place in UsCitiesByName().search("los angeles c")]
    assert labels == ["Los Angeles, California"]


def test_cities_by_name_do_not_forgive_typos():
    assert UsCitiesByName().search("denvr") == []


def test_cities_have_what_a_trip_needs():
    denver = UsCitiesByName().search("denver colorado")[0]
    assert (denver["lat"], denver["lon"]) == (39.73915, -104.9847)
    assert denver["timezone"] == "America/Denver"


def test_nothing_is_similar_to_random_letters():
    assert SimilarUsCities().search("xqzwk") == []
