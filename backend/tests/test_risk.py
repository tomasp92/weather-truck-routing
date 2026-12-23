import pytest

from routing.services.risk import Risk, Weather, assess, rain_risk, snow_risk, wind_risk

L, M, H, S, N = Risk


@pytest.mark.parametrize(
    "mph,expected",
    [
        (0, L),
        (24.9, L),
        (25, M),
        (34, M),
        (34.5, M),
        (35, H),
        (44.9, H),
        (45, S),
        (54.9, S),
        (55, N),
        (90, N),
    ],
)
def test_wind(mph, expected):
    assert wind_risk(mph) == expected


@pytest.mark.parametrize(
    "rate,expected",
    [
        (0, L),
        (0.099, L),
        (0.10, M),
        (0.249, M),
        (0.25, H),
        (0.499, H),
        (0.50, S),
        (1.00, S),
        (1.001, N),
    ],
)
def test_rain(rate, expected):
    assert rain_risk(rate) == expected


@pytest.mark.parametrize(
    "rate,expected",
    [(0, L), (0.49, L), (0.5, M), (0.99, M), (1.0, H), (1.99, H), (2.0, S), (3.0, S), (3.01, N)],
)
def test_snow(rate, expected):
    assert snow_risk(rate) == expected


def test_checkpoint_risk_is_the_worst_condition():
    result = assess(Weather(wind_mph=10, rain_in_h=0.3, snow_in_h=0.6), load_lb=0)
    assert (result.wind, result.rain, result.snow, result.risk) == (L, H, M, H)


@pytest.mark.parametrize(
    "wind,load,expected",
    [
        (55, 0, N),
        (45, 30_000, S),  # the rule says "over" 30,000
        (45, 30_001, N),
        (54.9, 45_000, N),
        (35, 40_000, H),  # the rule says "over" 40,000
        (35, 40_001, S),
        (44.9, 45_000, S),
        (34.9, 45_000, M),
    ],
)
def test_load_rules(wind, load, expected):
    assert assess(Weather(wind, 0, 0), load).risk == expected


def test_load_rule_never_lowers_the_risk():
    result = assess(Weather(wind_mph=40, rain_in_h=0, snow_in_h=4), load_lb=45_000)
    assert result.risk == N
    assert result.load_rule is None


def test_load_rule_is_reported():
    assert "30,000" in assess(Weather(50, 0, 0), 35_000).load_rule
    assert assess(Weather(50, 0, 0), 10_000).load_rule is None
