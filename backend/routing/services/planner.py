"""Builds a plan: routes -> checkpoints with ETAs -> weather -> risk -> recommendation."""

from datetime import UTC, datetime, timedelta

from routing import adapters
from routing.exceptions import MissingForecast

from .forecast import get_forecast
from .geo import Point, simplify
from .recommendation import RouteSummary, recommend, summarize
from .risk import Risk, assess
from .route import Route
from .route_finder import get_routes

INTERVALS = (10, 25, 50)


def max_checkpoints() -> int:
    """Leaves room for the heatmap, which is requested right after the plan."""
    return adapters.WEATHER_PROVIDER.points_per_minute * 2 // 3


def checkpoint_miles(total: float, interval: int) -> list[float]:
    """Origin, one every `interval` miles, and the destination."""
    miles = [float(m) for m in range(0, int(total) + 1, interval)]
    # Drop a last stop that is almost on top of the destination.
    if len(miles) > 1 and total - miles[-1] < interval * 0.2:
        miles.pop()
    return [*miles, total]


def choose_interval(routes: list[Route], requested: int) -> int:
    """The requested interval, or a wider one if it needs too many forecasts."""
    for interval in INTERVALS:
        count = sum(len(checkpoint_miles(r.miles, interval)) for r in routes)
        if interval >= requested and count <= max_checkpoints():
            return interval
    return INTERVALS[-1]


def iso(when: datetime) -> str:
    return when.astimezone(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")


def build_plan(
    origin: Point, destination: Point, departure: datetime, load_lb: float, interval: int
) -> dict:
    routes = get_routes(origin, destination)
    used_interval = choose_interval(routes, interval)

    stops = []  # per route: (mile, position, eta)
    for route in routes:
        stops.append(
            [
                (
                    mile,
                    route.position_at(mile),
                    departure + timedelta(seconds=route.seconds_at(mile)),
                )
                for mile in checkpoint_miles(route.miles, used_interval)
            ]
        )
    every_stop = [stop for route_stops in stops for stop in route_stops]
    forecast = get_forecast(
        [position for _, position, _ in every_stop],
        departure,
        max(eta for *_, eta in every_stop),
    )

    summaries, payload = [], []
    for number, (route, route_stops) in enumerate(zip(routes, stops), start=1):
        route_id = f"route-{number}"
        checkpoints = [_checkpoint(stop, forecast, load_lb) for stop in route_stops]
        summary = summarize(
            route_id,
            [c["mile"] for c in checkpoints],
            [Risk(c["risk"]) for c in checkpoints],
            route.duration_s,
        )
        summaries.append(summary)
        payload.append(_route(number, route, summary, checkpoints))

    recommended, reason = recommend(summaries)
    return {
        "departure": iso(departure),
        "load_lb": load_lb,
        "interval_miles": used_interval,
        "requested_interval_miles": interval,
        "provider": routes[0].provider,
        "routes": payload,
        "recommendation": {"route_id": recommended, "reason": reason},
    }


def _checkpoint(stop: tuple, forecast, load_lb: float) -> dict:
    mile, (lat, lon), eta = stop
    weather = forecast.at((lat, lon), eta)
    if weather is None:
        # A gap in the forecast must never look like good weather.
        raise MissingForecast()
    result = assess(weather, load_lb)
    return {
        "mile": round(mile, 1),
        "lat": round(lat, 5),
        "lon": round(lon, 5),
        "eta": iso(eta),
        "wind_mph": weather.wind_mph,
        "gust_mph": weather.gust_mph,
        "rain_in_h": weather.rain_in_h,
        "snow_in_h": weather.snow_in_h,
        "risk": int(result.risk),
        "wind_risk": int(result.wind),
        "rain_risk": int(result.rain),
        "snow_risk": int(result.snow),
        "load_rule": result.load_rule,
    }


def _route(number: int, route: Route, summary: RouteSummary, checkpoints: list[dict]) -> dict:
    return {
        "id": summary.route_id,
        "name": f"Route {number}",
        "miles": round(route.miles, 1),
        "duration_s": round(route.duration_s),
        "arrival": checkpoints[-1]["eta"],
        "geometry": [[round(lat, 4), round(lon, 4)] for lat, lon in simplify(route.points, 0.004)],
        "miles_by_risk": {level.name: miles for level, miles in summary.miles_by_risk.items()},
        "average_risk": summary.average_risk,
        "max_risk": int(summary.max_risk),
        "viable": summary.viable,
        "checkpoints": checkpoints,
    }
