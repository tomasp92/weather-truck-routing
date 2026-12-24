"""Each adapter turns its provider's format into the app's own."""

from datetime import UTC, date, datetime

import pytest
import requests

from routing.adapters.base import HourlyWeather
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
    def __init__(self, status, body=None, content=b""):
        self.status_code, self._body, self.content = status, body, content

    def json(self):
        return self._body


@pytest.fixture
def answer(monkeypatch):
    """Sets the provider's answer. Returns the list of requests it received."""

    def set_answer(status, body=None, content=b""):
        calls = []

        def fake(method, url, **kwargs):
            calls.append({"method": method, "url": url, **kwargs})
            return FakeResponse(status, body, content)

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


def nws_document(places=2):
    """Point 1 has data, and point 2 is outside the US."""

    def times(tag, *hours):
        return "".join(f"<{tag}>2026-12-23T{hour}:00:00-06:00</{tag}>" for hour in hours)

    def values(*numbers):
        return "".join(
            '<value xsi:nil="true"/>' if number is None else f"<value>{number}</value>"
            for number in numbers
        )

    def parameters(point, wind, gust, rain, snow):
        return f"""
        <parameters applicable-location="point{point}">
          <precipitation type="liquid" time-layout="totals">{values(rain)}</precipitation>
          <wind-speed type="sustained" time-layout="moments">{values(*wind)}</wind-speed>
          <precipitation type="snow" time-layout="totals">{values(snow)}</precipitation>
          <wind-speed type="gust" time-layout="moments">{values(*gust)}</wind-speed>
        </parameters>"""

    forecasts = [
        parameters(1, wind=(10, 20), gust=(30, None), rain=0.6, snow=6),
        parameters(2, wind=(None, None), gust=(None, None), rain=None, snow=None),
    ]
    # Midnight in UTC is 18:00 in these places.
    return f"""<dwml xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"><data>
        <time-layout><layout-key>moments</layout-key>
          {times("start-valid-time", 18, 20)}</time-layout>
        <time-layout><layout-key>totals</layout-key>
          {times("start-valid-time", 17)}{times("end-valid-time", 23)}</time-layout>
        {"".join(forecasts[:places])}</data></dwml>""".encode()


def test_nws_units_and_periods(answer):
    answer(200, content=nws_document())
    inside, outside = NationalWeatherService().fetch_hours([A, (52, -100)], DAY, DAY)
    midnight = int(datetime(2026, 12, 24, tzinfo=UTC).timestamp())

    def at(hour):
        return inside[midnight + hour * 3600]

    assert len(inside) == 24
    # 10 and 20 knots. Each wind holds until the next one, or for six hours.
    assert (at(0).wind_mph, at(0).gust_mph) == (11.5, 34.5)
    assert at(1).wind_mph == 11.5
    assert at(2).wind_mph == at(7).wind_mph == 23.0
    assert at(8).wind_mph is None

    # 0.6 in of rain and 6 in of snow in the six hours that end at 05:00 UTC.
    assert (at(0).rain_in, at(0).snow_in) == (0.1, 1)
    assert (at(5).rain_in, at(5).snow_in) == (0.1, 1)
    assert at(6).rain_in is None

    assert set(outside.values()) == {HourlyWeather(None, None, None, None)}


@pytest.mark.parametrize("content", [nws_document(places=1), b"<error/>", b"not XML"])
def test_nws_answer_without_all_the_places_is_a_failure(answer, content):
    answer(200, content=content)
    with pytest.raises(UpstreamError):
        NationalWeatherService().fetch_hours([A, B], DAY, DAY)


def test_nws_has_wind_for_a_trip_that_leaves_now(answer):
    answer(200, content=nws_document())
    (hours, _) = NationalWeatherService().fetch_hours([A, B], date(2026, 12, 23), DAY)
    first_wind = int(datetime(2026, 12, 24, tzinfo=UTC).timestamp())
    assert hours[first_wind - 3 * 3600].wind_mph == 11.5
    assert hours[first_wind - 4 * 3600].wind_mph is None


def test_open_meteo_is_not_asked_again_when_its_quota_runs_out(answer):
    calls = answer(429)
    with pytest.raises(UpstreamError):
        OpenMeteoWeather().fetch_hours([A], DAY, DAY)
    assert len(calls) == 1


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
