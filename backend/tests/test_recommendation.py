import pytest

from routing.services.recommendation import miles_represented, recommend, summarize
from routing.services.risk import Risk

L, M, H, S, N = Risk
MILES = [0, 25, 50, 75, 100]


def route(name, risks, hours=10):
    return summarize(name, MILES, risks, hours * 3600)


def test_miles_represented_cover_the_whole_route():
    assert miles_represented([0, 25, 50, 60]) == [12.5, 25, 17.5, 5]
    assert miles_represented([0]) == [0]


def test_summary():
    summary = route("a", [L, S, S, H, L])
    assert summary.miles_by_risk == {L: 25, M: 0, H: 25, S: 50, N: 0}
    assert summary.average_risk == 2.0
    assert summary.max_risk == S


@pytest.mark.parametrize(
    "best,other,reason",
    [
        # Each case would be lost on the following criteria, so order matters.
        (route("best", [H, H, H, H, H], 20), route("other", [L, S, L, L, L], 5), "Severe"),
        (route("best", [M, M, M, M, M], 20), route("other", [L, H, L, L, L], 5), "High"),
        (route("best", [L, M, L, L, L], 20), route("other", [L, M, M, L, L], 5), "average"),
        (route("best", [L, L, L, L, L], 5), route("other", [L, L, L, L, L], 6), "time"),
    ],
)
def test_criteria_cascade(best, other, reason):
    route_id, text = recommend([other, best])
    assert route_id == "best"
    assert reason in text


def test_no_travel_route_loses_to_any_viable_route():
    blocked = route("blocked", [L, N, L, L, L], 5)
    severe = route("severe", [S, S, S, S, S], 20)
    route_id, reason = recommend([blocked, severe])
    assert route_id == "severe"
    assert "No Travel" in reason


def test_nothing_is_recommended_when_every_route_is_blocked():
    route_id, reason = recommend([route("a", [N] * 5), route("b", [L, N, L, L, L])])
    assert route_id is None
    assert "Delay" in reason


def test_full_tie():
    route_id, reason = recommend([route("a", [L] * 5), route("b", [L] * 5)])
    assert route_id == "a"
    assert "ties" in reason
