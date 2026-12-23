from datetime import UTC, datetime, timedelta

import pytest
import requests

from routing.exceptions import NoRouteFound, UpstreamError
from routing.services import routing_client, weather_client
from routing.services.geocoding_client import search_places
from routing.services.http import request_json
from routing.services.routing_client import build_route, get_routes, is_different

ORIGIN, DESTINATION = (40.0, -100.0), (40.0, -95.0)


class FakeResponse:
    def __init__(self, status, body=None):
        self.status_code, self._body = status, body

    def json(self):
        return self._body


def straight(bulge=0.0, hours=5.0):
    """A route that leaves the straight line by `bulge` degrees."""
    points = [ORIGIN, (40 + bulge, -99.0), (40 + bulge, -96.0), DESTINATION]
    return build_route(points, [(265, hours * 3600)], "fake")


# --- HTTP -------------------------------------------------------------------


def test_retries_and_then_succeeds(monkeypatch):
    answers = [FakeResponse(503), requests.ConnectionError(), FakeResponse(200, {"ok": 1})]

    def fake(*args, **kwargs):
        answer = answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer

    monkeypatch.setattr(requests, "request", fake)
    assert request_json("GET", "http://x", service="test") == (200, {"ok": 1})


def test_gives_up_with_a_clear_error(monkeypatch):
    monkeypatch.setattr(requests, "request", lambda *a, **k: FakeResponse(429))
    with pytest.raises(UpstreamError, match="weather"):
        request_json("GET", "http://x", service="weather")


# --- Routing ----------------------------------------------------------------


def test_eta_follows_the_speed_of_each_segment():
    # 50 miles in 1 h, then 50 miles in 2 h.
    route = build_route([ORIGIN, DESTINATION], [(50, 3600), (50, 7200)], "fake")
    assert route.seconds_at(25) == 1800
    assert route.seconds_at(75) == 7200
    assert route.duration_s == 10800
    assert route.miles == pytest.approx(100)
    assert route.position_at(50)[1] == pytest.approx(-97.5)
    assert route.position_at(0) == ORIGIN
    assert route.position_at(100) == pytest.approx(DESTINATION)


def test_is_different():
    assert not is_different(straight(0.01), straight())
    assert is_different(straight(0.5), straight())


def test_missing_alternatives_are_filled_with_detours(monkeypatch):
    calls = []

    def valhalla(stops, alternatives):
        calls.append(stops)
        if len(stops) == 2:
            return [straight()]
        # The first detour is the same road, so it has to be skipped.
        return [straight({2: 0.01, 3: 0.5, 4: -0.5}[len(calls)], hours=6)]

    monkeypatch.setattr(routing_client, "fetch_valhalla", valhalla)
    routes = get_routes(ORIGIN, DESTINATION)
    assert len(routes) == 3
    assert len(calls) == 4
    assert routes[0].duration_s < routes[1].duration_s


def test_falls_back_to_osrm(monkeypatch):
    def broken(*args):
        raise UpstreamError()

    osrm = [straight(0.5, 7), straight(0, 5), straight(-0.5, 6)]
    monkeypatch.setattr(routing_client, "fetch_valhalla", broken)
    monkeypatch.setattr(routing_client, "fetch_osrm", lambda *a: osrm)
    assert [r.duration_s / 3600 for r in get_routes(ORIGIN, DESTINATION)] == [5, 6, 7]


def test_long_trips_skip_valhalla(monkeypatch):
    osrm = [straight(0), straight(0.5), straight(-0.5)]
    monkeypatch.setattr(routing_client, "fetch_valhalla", lambda *a: pytest.fail("called"))
    monkeypatch.setattr(routing_client, "fetch_osrm", lambda *a: osrm)
    assert len(get_routes((40.7, -74.0), (34.0, -118.2))) == 3


def test_no_route(monkeypatch):
    monkeypatch.setattr(routing_client, "fetch_valhalla", lambda *a: [])
    monkeypatch.setattr(routing_client, "fetch_osrm", lambda *a: [])
    with pytest.raises(NoRouteFound):
        get_routes(ORIGIN, DESTINATION)


# --- Weather ----------------------------------------------------------------

NOON = datetime(2026, 12, 24, 12, tzinfo=UTC)


def fake_open_meteo(calls):
    """Each hour's wind is the hour of the day; its rain is a tenth of that."""

    def fake(method, url, params, **kwargs):
        calls.append(params)
        start = datetime.fromisoformat(params["start_date"]).replace(tzinfo=UTC)
        end = datetime.fromisoformat(params["end_date"]).replace(tzinfo=UTC)
        count = ((end - start).days + 1) * 24
        times = [start + timedelta(hours=h) for h in range(count)]
        hourly = {
            "time": [int(t.timestamp()) for t in times],
            "wind_speed_10m": [t.hour for t in times],
            "wind_gusts_10m": [t.hour * 2 for t in times],
            "rain": [t.hour / 10 for t in times],
            "showers": [0.05 for _ in times],
            "snowfall": [0 for _ in times],
        }
        places = [{"hourly": hourly} for _ in params["latitude"].split(",")]
        return FakeResponse(200, places if len(places) > 1 else places[0])

    return fake


def test_weather_uses_the_right_hours(monkeypatch):
    monkeypatch.setattr(requests, "request", fake_open_meteo([]))
    forecast = weather_client.get_forecast([(40, -100)], NOON, NOON + timedelta(hours=3))

    early = forecast.at((40, -100), NOON + timedelta(minutes=20))
    assert early.wind_mph == 12  # nearest hour
    assert early.rain_in_h == pytest.approx(1.35)  # hour ending at 13:00, plus showers

    late = forecast.at((40, -100), NOON + timedelta(minutes=40))
    assert late.wind_mph == 13
    assert late.rain_in_h == pytest.approx(1.35)


def test_weather_outside_the_forecast_is_none(monkeypatch):
    monkeypatch.setattr(requests, "request", fake_open_meteo([]))
    forecast = weather_client.get_forecast([(40, -100)], NOON, NOON)
    assert forecast.at((40, -100), NOON + timedelta(days=5)) is None
    assert forecast.at((10, 10), NOON) is None


def test_weather_is_batched_and_cached(monkeypatch):
    calls = []
    monkeypatch.setattr(requests, "request", fake_open_meteo(calls))
    points = [(30 + i / 10, -100) for i in range(150)]

    weather_client.get_forecast(points, NOON, NOON)
    assert sorted(len(c["latitude"].split(",")) for c in calls) == [50, 100]

    weather_client.get_forecast(points, NOON, NOON)
    # Two points of the same 0.1 degree cell need one location only.
    weather_client.get_forecast([(50, -90), (50.01, -90.01)], NOON, NOON)
    assert len(calls) == 3
    assert calls[-1]["latitude"] == "50"


# --- Geocoding --------------------------------------------------------------


def test_geocoding_keeps_only_populated_places(monkeypatch):
    base = {"latitude": 41.85, "longitude": -87.65, "timezone": "America/Chicago"}
    results = [
        base | {"name": "Chicago", "admin1": "Illinois", "feature_code": "PPLA2"},
        base | {"name": "Chicago Airport", "admin1": "Illinois", "feature_code": "AIRP"},
    ]
    monkeypatch.setattr(requests, "request", lambda *a, **k: FakeResponse(200, {"results": results}))
    assert [p["label"] for p in search_places("chicago")] == ["Chicago, Illinois"]
