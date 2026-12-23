"""Builds a plan: routes -> checkpoints with ETAs -> weather -> risk -> recommendation."""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from routing.exceptions import MissingForecast

from .forecast import Forecast, get_forecast
from .geo import Point, simplify
from .quota import lowest_points_per_minute
from .recommendation import RouteSummary, recommend, summarize
from .risk import Assessment, Weather, assess
from .route import Route
from .route_finder import get_routes

CHECKPOINT_INTERVALS_MILES = (10, 25, 50)
GEOMETRY_TOLERANCE_DEGREES = 0.004  # what the map needs, not what the ETAs need


@dataclass(frozen=True)
class PlannedStop:
    """A checkpoint of a route, before its weather is known."""

    mile: float
    position: Point
    eta: datetime


@dataclass(frozen=True)
class Checkpoint:
    """A stop with the weather the truck will meet there, and its risk."""

    stop: PlannedStop
    weather: Weather
    assessment: Assessment


def max_checkpoints() -> int:
    """Leaves room for the heatmap, which is requested right after the plan."""
    return lowest_points_per_minute() * 2 // 3


def checkpoint_miles(total: float, interval: int) -> list[float]:
    """Origin, one every `interval` miles, and the destination."""
    miles = [float(m) for m in range(0, int(total) + 1, interval)]
    # Drop a last stop that is almost on top of the destination.
    if len(miles) > 1 and total - miles[-1] < interval * 0.2:
        miles.pop()
    return [*miles, total]


def choose_interval(routes: list[Route], requested: int) -> int:
    """The requested interval, or a wider one if it needs too many forecasts."""
    for interval in CHECKPOINT_INTERVALS_MILES:
        count = sum(len(checkpoint_miles(r.miles, interval)) for r in routes)
        if interval >= requested and count <= max_checkpoints():
            return interval
    return CHECKPOINT_INTERVALS_MILES[-1]


def plan_stops(route: Route, departure: datetime, interval: int) -> list[PlannedStop]:
    return [
        PlannedStop(
            mile=mile,
            position=route.position_at(mile),
            eta=departure + timedelta(seconds=route.seconds_at(mile)),
        )
        for mile in checkpoint_miles(route.miles, interval)
    ]


def fetch_forecast_for_stops(stops: list[PlannedStop]) -> Forecast:
    etas = [stop.eta for stop in stops]
    return get_forecast([stop.position for stop in stops], min(etas), max(etas))


def assess_stop(stop: PlannedStop, forecast: Forecast, load_lb: float) -> Checkpoint:
    weather = forecast.at(stop.position, stop.eta)
    if weather is None:
        # A gap in the forecast must never look like good weather.
        raise MissingForecast()
    return Checkpoint(stop, weather, assess(weather, load_lb))


def summarize_route(route_id: str, route: Route, checkpoints: list[Checkpoint]) -> RouteSummary:
    return summarize(
        route_id,
        [checkpoint.stop.mile for checkpoint in checkpoints],
        [checkpoint.assessment.risk for checkpoint in checkpoints],
        route.duration_s,
    )


def build_plan(
    origin: Point,
    destination: Point,
    departure: datetime,
    load_lb: float,
    requested_interval: int,
) -> dict:
    routes = get_routes(origin, destination)
    interval = choose_interval(routes, requested_interval)

    stops_by_route = [plan_stops(route, departure, interval) for route in routes]
    # One request for all the routes, because they share many places.
    forecast = fetch_forecast_for_stops([stop for stops in stops_by_route for stop in stops])
    checkpoints_by_route = [
        [assess_stop(stop, forecast, load_lb) for stop in stops] for stops in stops_by_route
    ]

    summaries = [
        summarize_route(f"route-{number}", route, checkpoints)
        for number, (route, checkpoints) in enumerate(zip(routes, checkpoints_by_route), start=1)
    ]
    recommended_id, reason = recommend(summaries)
    return {
        "departure": to_utc_iso(departure),
        "load_lb": load_lb,
        "interval_miles": interval,
        "requested_interval_miles": requested_interval,
        "provider": routes[0].provider,
        "weather_provider": forecast.provider_name,
        "routes": [
            _route_payload(f"Route {number}", route, summary, checkpoints)
            for number, (route, summary, checkpoints) in enumerate(
                zip(routes, summaries, checkpoints_by_route), start=1
            )
        ],
        "recommendation": {"route_id": recommended_id, "reason": reason},
    }


# --- The format of the response ---------------------------------------------


def to_utc_iso(moment: datetime) -> str:
    return moment.astimezone(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")


def _route_payload(
    name: str, route: Route, summary: RouteSummary, checkpoints: list[Checkpoint]
) -> dict:
    geometry = simplify(route.points, GEOMETRY_TOLERANCE_DEGREES)
    return {
        "id": summary.route_id,
        "name": name,
        "miles": round(route.miles, 1),
        "duration_s": round(route.duration_s),
        "arrival": to_utc_iso(checkpoints[-1].stop.eta),
        "geometry": [[round(lat, 4), round(lon, 4)] for lat, lon in geometry],
        "miles_by_risk": {level.name: miles for level, miles in summary.miles_by_risk.items()},
        "average_risk": summary.average_risk,
        "max_risk": int(summary.max_risk),
        "viable": summary.viable,
        "checkpoints": [_checkpoint_payload(checkpoint) for checkpoint in checkpoints],
    }


def _checkpoint_payload(checkpoint: Checkpoint) -> dict:
    stop, weather, assessment = checkpoint.stop, checkpoint.weather, checkpoint.assessment
    lat, lon = stop.position
    return {
        "mile": round(stop.mile, 1),
        "lat": round(lat, 5),
        "lon": round(lon, 5),
        "eta": to_utc_iso(stop.eta),
        "wind_mph": weather.wind_mph,
        "gust_mph": weather.gust_mph,
        "rain_in_h": weather.rain_in_h,
        "snow_in_h": weather.snow_in_h,
        "risk": int(assessment.risk),
        "wind_risk": int(assessment.wind),
        "rain_risk": int(assessment.rain),
        "snow_risk": int(assessment.snow),
        "load_rule": assessment.load_rule,
    }
