from datetime import timedelta
from zoneinfo import ZoneInfo

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from routing.exceptions import WeatherBusy
from routing.models import RoutePlan
from routing.services import planner
from routing.services.heatmap import corridor_grid, max_cells
from routing.services.planner import checkpoint_miles, choose_interval
from routing.services.risk import Weather
from routing.services.route import build_route

pytestmark = pytest.mark.django_db
CHICAGO_TZ = ZoneInfo("America/Chicago")


def make_route(lat, hours):
    points = [(40.0, -100.0), (lat, -99.0), (lat, -96.0), (40.0, -95.0)]
    return build_route(points, [(300, hours * 3600)], "fake")


ROUTES = [make_route(40.0, 5), make_route(41.0, 6), make_route(39.0, 7)]


class FakeForecast:
    provider_name = "fake weather"

    def __init__(self, weather_at):
        self.at = weather_at


@pytest.fixture
def upstream(monkeypatch):
    """Fake routes; wind of 50 mph on the direct line and calm elsewhere."""

    def weather(point, when):
        return Weather(wind_mph=50 if abs(point[0] - 40) < 0.2 else 5, rain_in_h=0, snow_in_h=0)

    def fake(*args):
        return FakeForecast(weather)

    monkeypatch.setattr(planner, "get_routes", lambda *args: ROUTES)
    monkeypatch.setattr(planner, "get_forecast", fake)
    monkeypatch.setattr("routing.services.heatmap.get_forecast", fake)


def local(delta):
    return (timezone.now() + delta).astimezone(CHICAGO_TZ).strftime("%Y-%m-%dT%H:%M")


def payload(**changes):
    place = {"timezone": "America/Chicago"}
    return {
        "origin": place | {"label": "A", "lat": 40.0, "lon": -100.0},
        "destination": place | {"label": "B", "lat": 40.0, "lon": -95.0},
        "departure": local(timedelta(hours=2)),
        "load_lb": 20_000,
        "interval_miles": 50,
    } | changes


def post(body, **extra):
    return APIClient().post("/api/routes/plan/", body, format="json", **extra)


def test_plan(upstream):
    response = post(payload())
    data = response.json()
    assert response.status_code == 201
    assert len(data["routes"]) == 3
    assert data["weather_provider"] == "fake weather"

    direct = data["routes"][0]
    assert [c["mile"] for c in direct["checkpoints"]] == [0, 50, 100, 150, 200, 250, 300]
    assert direct["miles_by_risk"]["SEVERE"] == 300
    # Route 1 is the fastest, but the other two have fewer Severe miles.
    assert data["recommendation"]["route_id"] != "route-1"


def test_etas_start_at_the_local_departure(upstream):
    body = payload()
    data = post(body).json()
    parse = timezone.datetime.fromisoformat
    start = parse(data["routes"][0]["checkpoints"][0]["eta"])
    assert start.astimezone(CHICAGO_TZ).strftime("%Y-%m-%dT%H:%M") == body["departure"]
    assert parse(data["routes"][0]["arrival"]) - start == timedelta(hours=5)


def test_heavy_load_blocks_the_windy_route(upstream):
    data = post(payload(load_lb=35_000)).json()
    assert data["routes"][0]["viable"] is False
    assert "30,000" in data["routes"][0]["checkpoints"][1]["load_rule"]


def test_a_forecast_gap_is_an_error_not_good_weather(upstream, monkeypatch):
    monkeypatch.setattr(planner, "get_forecast", lambda *a: FakeForecast(lambda *b: None))
    assert post(payload()).status_code == 502


@pytest.mark.parametrize(
    "changes,field",
    [
        ({"departure": local(timedelta(hours=-3))}, "departure"),
        ({"departure": local(timedelta(days=12))}, "departure"),
        ({"departure": "2026-13-45T99:00"}, "departure"),
        ({"load_lb": -1}, "load_lb"),
        ({"load_lb": "heavy"}, "load_lb"),
        ({"interval_miles": 7}, "interval_miles"),
        ({"destination": payload()["origin"]}, "destination"),
        ({"origin": payload()["origin"] | {"timezone": "Mars/Base"}}, "origin"),
        ({"origin": None}, "origin"),
    ],
)
def test_validation(changes, field):
    response = post(payload(**changes))
    assert response.status_code == 400
    assert field in response.json()["errors"]


def test_heatmap(upstream):
    plan_id = post(payload()).json()["id"]
    data = APIClient().get("/api/routes/heatmap/", {"plan_id": plan_id}).json()
    assert all(len(cell["risk"]) == 49 for cell in data["cells"])
    assert {level for cell in data["cells"] for level in cell["risk"]} == {0, 3}


def test_plans_older_than_a_day_are_deleted(upstream):
    old_id, recent_id = (post(payload()).json()["id"] for _ in range(2))
    for plan_id, age in ((old_id, timedelta(hours=25)), (recent_id, timedelta(hours=23))):
        RoutePlan.objects.filter(id=plan_id).update(created_at=timezone.now() - age)

    post(payload())
    assert not RoutePlan.objects.filter(id=old_id).exists()
    assert RoutePlan.objects.filter(id=recent_id).exists()


def test_only_the_page_served_apart_can_read_the_api(settings):
    page = "https://page.example"
    settings.CORS_ALLOWED_ORIGINS = [page]
    allowed = APIClient().get("/api/health/", HTTP_ORIGIN=page)
    other = APIClient().get("/api/health/", HTTP_ORIGIN="https://other.example")
    assert allowed.data == {"status": "ok"}
    assert allowed["Access-Control-Allow-Origin"] == page
    assert "Access-Control-Allow-Origin" not in other


def test_other_sites_are_told_which_site_sends_the_request():
    # Without it, OpenStreetMap answers "Access blocked" instead of the map.
    response = APIClient().get("/api/geocode/")
    assert response["Referrer-Policy"] == "strict-origin-when-cross-origin"


def test_heatmap_errors():
    get = APIClient().get
    assert get("/api/routes/heatmap/", {"plan_id": "nope"}).status_code == 400
    unknown = "00000000-0000-4000-8000-000000000000"
    assert get("/api/routes/heatmap/", {"plan_id": unknown}).status_code == 404


def test_too_many_plans_from_one_address(upstream):
    for _ in range(10):
        assert post(payload()).status_code == 201
    response = post(payload())
    assert response.status_code == 429
    assert "throttled" in response.json()["detail"]

    # A made-up header does not get around the limit. Another address is free.
    assert post(payload(), HTTP_X_FORWARDED_FOR="1.2.3.4").status_code == 429
    assert post(payload(), REMOTE_ADDR="5.6.7.8").status_code == 201


def test_weather_quota_says_when_to_come_back(upstream, monkeypatch):
    def busy(*args):
        raise WeatherBusy(34)

    monkeypatch.setattr(planner, "get_forecast", busy)
    response = post(payload())
    assert response.status_code == 503
    assert response["Retry-After"] == "34"
    assert "34 seconds" in response.json()["detail"]


def test_checkpoint_miles():
    assert checkpoint_miles(60, 25) == [0, 25, 50, 60]
    assert checkpoint_miles(52, 25) == [0, 25, 52]  # 50 would sit on the destination
    assert checkpoint_miles(8, 25) == [0, 8]


def test_interval_widens_on_very_long_trips():
    long = build_route([(40, -120), (40, -75)], [(2800, 180_000)], "fake")
    assert choose_interval([long] * 3, 10) == 25
    assert choose_interval(ROUTES, 10) == 10


def test_grid_stays_within_the_limit_and_covers_the_route():
    coast_to_coast = [(40.0, -120.0), (40.0, -75.0)]
    centres, height, width = corridor_grid([coast_to_coast])
    assert len(centres) <= max_cells()
    for lon in range(-120, -74):
        assert any(abs(40 - c[0]) <= height and abs(lon - c[1]) <= width for c in centres)
