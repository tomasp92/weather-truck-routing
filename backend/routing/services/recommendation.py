"""Route-level risk summary and recommendation. Pure functions, no I/O."""

from dataclasses import dataclass

from .risk import Risk


@dataclass(frozen=True)
class RouteSummary:
    route_id: str
    miles_by_risk: dict[Risk, float]
    average_risk: float
    max_risk: Risk
    duration_s: float

    @property
    def viable(self) -> bool:
        return self.max_risk < Risk.NO_TRAVEL


def miles_represented(miles: list[float]) -> list[float]:
    """Miles each checkpoint stands for: halfway to each of its neighbours."""
    if len(miles) == 1:
        return [0.0]
    edges = [miles[0], *((a + b) / 2 for a, b in zip(miles, miles[1:])), miles[-1]]
    return [end - start for start, end in zip(edges, edges[1:])]


def summarize(
    route_id: str, miles: list[float], risks: list[Risk], duration_s: float
) -> RouteSummary:
    weights = miles_represented(miles)
    by_risk = {level: 0.0 for level in Risk}
    for weight, risk in zip(weights, risks):
        by_risk[risk] += weight
    total = sum(weights)
    average = sum(w * r for w, r in zip(weights, risks)) / total if total else max(risks)
    return RouteSummary(
        route_id=route_id,
        # Rounded so that differences nobody would notice don't decide a tie.
        miles_by_risk={level: round(value, 1) for level, value in by_risk.items()},
        average_risk=round(average, 2),
        max_risk=max(risks),
        duration_s=duration_s,
    )


# In order of preference; the first difference decides.
CRITERIA = (
    ("fewer Severe miles", lambda s: s.miles_by_risk[Risk.SEVERE]),
    ("fewer High miles", lambda s: s.miles_by_risk[Risk.HIGH]),
    ("a lower average risk", lambda s: s.average_risk),
    ("a shorter travel time", lambda s: s.duration_s),
)


def recommend(summaries: list[RouteSummary]) -> tuple[str | None, str]:
    """Return the recommended route id and a one-line reason."""
    viable = [s for s in summaries if s.viable]
    if not viable:
        return None, (
            "Every route crosses No Travel conditions. "
            "Delay the departure or change the load."
        )

    ranked = sorted(viable, key=lambda s: tuple(value(s) for _, value in CRITERIA))
    best = ranked[0]
    if len(ranked) == 1:
        if len(summaries) == 1:
            return best.route_id, "It is the only route available."
        return best.route_id, "It is the only route without No Travel conditions."

    for label, value in CRITERIA:
        if value(best) != value(ranked[1]):
            return best.route_id, f"It has {label} than the next best route."
    return best.route_id, "It ties with the next best route on every criterion."
