from datetime import UTC, datetime, timedelta
from unittest.mock import Mock

import pytest

from routing import adapters
from routing.adapters.base import HourlyWeather
from routing.adapters.similar_us_cities import SimilarUsCities
from routing.exceptions import NoRouteFound, UpstreamError, WeatherBusy
from routing.services import route_finder
from routing.services.forecast import get_forecast
from routing.services.places import search_places
from routing.services.route import build_route
from routing.services.route_finder import get_routes, is_different

ORIGIN, DESTINATION = (40.0, -100.0), (40.0, -95.0)


class FakeRouting:
    name = "fake"

    def __init__(self, fetch, max_miles=None):
        self.fetch_routes, self.max_miles = fetch, max_miles


@pytest.fixture
def use_routing(monkeypatch):
    return lambda *providers: monkeypatch.setattr(adapters, "ROUTING_PROVIDERS", providers)


def straight(bulge=0.0, hours=5.0):
    """A route that leaves the straight line by `bulge` degrees."""
    points = [ORIGIN, (40 + bulge, -99.0), (40 + bulge, -96.0), DESTINATION]
    return build_route(points, [(265, hours * 3600)], "fake")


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


def test_missing_alternatives_are_filled_with_detours(use_routing):
    calls = []

    def fetch(stops, alternatives):
        calls.append(stops)
        if len(stops) == 2:
            return [straight()]
        # The first detour is the same road, so it has to be skipped.
        return [straight({2: 0.01, 3: 0.5, 4: -0.5}[len(calls)], hours=6)]

    use_routing(FakeRouting(fetch))
    routes = get_routes(ORIGIN, DESTINATION)
    assert len(routes) == 3
    assert len(calls) == 4
    assert routes[0].duration_s < routes[1].duration_s


def test_falls_back_to_the_next_provider(use_routing, caplog):
    def broken(*args):
        raise UpstreamError()

    routes = [straight(0.5, 7), straight(0, 5), straight(-0.5, 6)]
    use_routing(FakeRouting(broken), FakeRouting(lambda *a: routes))
    assert [r.duration_s / 3600 for r in get_routes(ORIGIN, DESTINATION)] == [5, 6, 7]
    assert "fake is down" in caplog.text


def test_a_failed_detour_keeps_the_routes_already_found(use_routing):
    def fetch(stops, alternatives):
        if len(stops) > 2:
            raise UpstreamError()
        return [straight()]

    use_routing(FakeRouting(fetch))
    assert len(get_routes(ORIGIN, DESTINATION)) == 1


def test_routes_found_after_a_failure_are_cached_for_less_time(use_routing, monkeypatch):
    def fail(*args):
        raise UpstreamError()

    def fail_on_detours(stops, alternatives):
        return fail() if len(stops) > 2 else [straight()]

    cached_for = []
    monkeypatch.setattr(
        route_finder.cache, "set", lambda key, routes, seconds: cached_for.append(seconds)
    )
    three_routes = FakeRouting(lambda *args: [straight(0), straight(0.5), straight(-0.5)])

    for providers in (
        [three_routes],
        [FakeRouting(fail), three_routes],
        [FakeRouting(fail_on_detours)],
    ):
        use_routing(*providers)
        get_routes(ORIGIN, DESTINATION)
    assert cached_for == [24 * 3600, 300, 300]


def test_long_trips_skip_providers_that_reject_them(use_routing):
    routes = [straight(0), straight(0.5), straight(-0.5)]
    limited = FakeRouting(lambda *a: pytest.fail("called"), max_miles=880)
    use_routing(limited, FakeRouting(lambda *a: routes))
    assert len(get_routes((40.7, -74.0), (34.0, -118.2))) == 3


def test_no_route(use_routing):
    use_routing(FakeRouting(lambda *a: []), FakeRouting(lambda *a: []))
    with pytest.raises(NoRouteFound):
        get_routes(ORIGIN, DESTINATION)


# --- Weather ----------------------------------------------------------------

NOON = datetime(2026, 12, 24, 12, tzinfo=UTC)


class FakeWeather:
    """Each hour's wind is the hour of the day; its rain is a tenth of that."""

    name = "fake"
    batch_size = 100
    max_parallel_requests = 3
    points_per_minute = 600

    def __init__(self):
        self.calls = []

    def fetch_hours(self, points, start, end):
        self.calls.append(points)
        midnight = datetime(start.year, start.month, start.day, tzinfo=UTC)
        times = [midnight + timedelta(hours=h) for h in range(((end - start).days + 1) * 24)]
        hours = {
            int(t.timestamp()): HourlyWeather(t.hour, t.hour * 2, t.hour / 10, 0) for t in times
        }
        return [hours for _ in points]


@pytest.fixture
def weather(monkeypatch):
    fake = FakeWeather()
    monkeypatch.setattr(adapters, "WEATHER_PROVIDERS", (fake,))
    return fake


class BackupWeather(FakeWeather):
    name = "backup"
    points_per_minute = None


@pytest.fixture
def backup_weather(weather, monkeypatch):
    backup = BackupWeather()
    monkeypatch.setattr(adapters, "WEATHER_PROVIDERS", (weather, backup))
    return backup


def test_weather_uses_the_right_hours(weather):
    forecast = get_forecast([(40, -100)], NOON, NOON + timedelta(hours=3))

    early = forecast.at((40, -100), NOON + timedelta(minutes=20))
    assert early.wind_mph == 12  # nearest hour
    assert early.rain_in_h == pytest.approx(1.3)  # hour ending at 13:00

    late = forecast.at((40, -100), NOON + timedelta(minutes=40))
    assert late.wind_mph == 13
    assert late.rain_in_h == pytest.approx(1.3)


def test_weather_outside_the_forecast_is_none(weather):
    forecast = get_forecast([(40, -100)], NOON, NOON)
    assert forecast.at((40, -100), NOON + timedelta(days=5)) is None
    assert forecast.at((10, 10), NOON) is None


def test_weather_is_batched_and_cached(weather):
    points = [(30 + i / 10, -100) for i in range(150)]

    get_forecast(points, NOON, NOON)
    assert sorted(len(points) for points in weather.calls) == [50, 100]

    get_forecast(points, NOON, NOON)
    # Two points of the same 0.1 degree cell need one location only.
    get_forecast([(50, -90), (50.01, -90.01)], NOON, NOON)
    assert len(weather.calls) == 3
    assert weather.calls[-1] == [(50, -90)]


def test_weather_quota(weather, monkeypatch):
    clock = [1000.0]
    monkeypatch.setattr("routing.services.quota.time.time", lambda: clock[0])

    def ask(lat, count):
        get_forecast([(lat, -100 + i / 10) for i in range(count)], NOON, NOON)

    ask(30, 400)
    clock[0] += 20
    ask(31, 150)
    requests_before = len(weather.calls)

    with pytest.raises(WeatherBusy) as busy:
        ask(32, 100)
    assert busy.value.wait == 40  # when the first 400 points leave the window
    assert len(weather.calls) == requests_before
    ask(30, 400)  # cached points are free

    clock[0] += 41
    ask(32, 100)


def test_a_failed_batch_does_not_waste_the_others(weather, monkeypatch):
    fetch_hours = weather.fetch_hours

    def fail_on_the_last_batch(points, start, end):
        if len(points) < weather.batch_size:
            raise UpstreamError()
        return fetch_hours(points, start, end)

    points = [(30 + i / 10, -100) for i in range(280)]
    monkeypatch.setattr(weather, "fetch_hours", fail_on_the_last_batch)
    with pytest.raises(UpstreamError):
        get_forecast(points, NOON, NOON)

    monkeypatch.setattr(weather, "fetch_hours", fetch_hours)
    get_forecast(points, NOON, NOON)
    assert sorted(len(points) for points in weather.calls) == [80, 100, 100]


def test_the_backup_answers_when_the_first_provider_fails(weather, backup_weather, monkeypatch):
    attempts = []

    def fail(*args):
        attempts.append(args)
        raise UpstreamError()

    monkeypatch.setattr(weather, "fetch_hours", fail)
    assert get_forecast([(40, -100)], NOON, NOON).provider_name == "backup"
    # The one that failed rests for a while, so the next plan does not wait for it.
    assert get_forecast([(41, -100)], NOON, NOON).provider_name == "backup"
    assert len(attempts) == 1


def test_the_backup_answers_all_the_points_when_the_quota_runs_out(weather, backup_weather):
    many = [(30 + i / 10, -100) for i in range(580)]
    assert get_forecast(many, NOON, NOON).provider_name == "fake"

    # 30 of them are cached, but the providers are not mixed in one forecast.
    others = [(30 + i / 10, -100) for i in range(550, 610)]
    assert get_forecast(others, NOON, NOON).provider_name == "backup"
    assert sum(len(points) for points in backup_weather.calls) == 60


def test_the_first_failure_is_reported_when_no_provider_answers(
    weather, backup_weather, monkeypatch
):
    def fail_with(message):
        def fail(*args):
            raise UpstreamError(message)

        return fail

    monkeypatch.setattr(weather, "fetch_hours", fail_with("first"))
    monkeypatch.setattr(backup_weather, "fetch_hours", fail_with("backup"))
    with pytest.raises(UpstreamError, match="first"):
        get_forecast([(40, -100)], NOON, NOON)


# --- Places -----------------------------------------------------------------


def test_places_are_cached(monkeypatch):
    class FakePlaces:
        queries = []

        def search(self, query):
            self.queries.append(query)
            return []

    monkeypatch.setattr(adapters, "PLACE_PROVIDERS", (FakePlaces(),))
    search_places("New  York")
    search_places("new york")
    assert FakePlaces.queries == ["new york"]


@pytest.mark.parametrize("first_answer", [[], UpstreamError()])
def test_similar_cities_answer_when_the_first_search_has_nothing(monkeypatch, first_answer):
    first = Mock(search=Mock(side_effect=[first_answer]))
    monkeypatch.setattr(adapters, "PLACE_PROVIDERS", (first, SimilarUsCities()))
    assert search_places("denver colo")[0]["label"] == "Denver, Colorado"


def test_a_failed_search_is_not_reported_as_no_places(monkeypatch):
    first = Mock(search=Mock(side_effect=UpstreamError()))
    monkeypatch.setattr(adapters, "PLACE_PROVIDERS", (first, SimilarUsCities()))
    for _ in range(2):  # and it is not cached
        with pytest.raises(UpstreamError):
            search_places("xqzwk")
