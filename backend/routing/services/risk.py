"""Weather risk rules. Pure functions, no I/O."""

from bisect import bisect_right
from dataclasses import dataclass
from enum import IntEnum


class Risk(IntEnum):
    LOW = 0
    MODERATE = 1
    HIGH = 2
    SEVERE = 3
    NO_TRAVEL = 4


# Lower bound (inclusive) of Moderate, High and Severe, in that order.
WIND_MPH = (25, 35, 45)
RAIN_IN_H = (0.10, 0.25, 0.50)
SNOW_IN_H = (0.5, 1.0, 2.0)

WIND_NO_TRAVEL_MPH = 55  # inclusive: ">= 55"
RAIN_NO_TRAVEL_IN_H = 1.00  # exclusive: "> 1.00"
SNOW_NO_TRAVEL_IN_H = 3.0  # exclusive: "> 3.0"

HEAVY_LOAD_LB = 30_000
VERY_HEAVY_LOAD_LB = 40_000


@dataclass(frozen=True)
class Weather:
    wind_mph: float
    rain_in_h: float
    snow_in_h: float
    gust_mph: float | None = None  # shown to the user, not used for the risk


@dataclass(frozen=True)
class Assessment:
    risk: Risk
    wind: Risk
    rain: Risk
    snow: Risk
    load_rule: str | None = None


def _risk_level_for(value: float, bounds: tuple[float, ...]) -> Risk:
    return Risk(bisect_right(bounds, value))


def wind_risk(mph: float) -> Risk:
    return Risk.NO_TRAVEL if mph >= WIND_NO_TRAVEL_MPH else _risk_level_for(mph, WIND_MPH)


def rain_risk(in_h: float) -> Risk:
    return Risk.NO_TRAVEL if in_h > RAIN_NO_TRAVEL_IN_H else _risk_level_for(in_h, RAIN_IN_H)


def snow_risk(in_h: float) -> Risk:
    return Risk.NO_TRAVEL if in_h > SNOW_NO_TRAVEL_IN_H else _risk_level_for(in_h, SNOW_IN_H)


def assess(weather: Weather, load_lb: float) -> Assessment:
    """Worst of the three conditions, then raised by the load rules."""
    wind = wind_risk(weather.wind_mph)
    rain = rain_risk(weather.rain_in_h)
    snow = snow_risk(weather.snow_in_h)
    risk = max(wind, rain, snow)

    # Wind >= 55 mph is already No Travel for any load through wind_risk().
    rule = None
    if wind == Risk.SEVERE and load_lb > HEAVY_LOAD_LB:
        risk, rule = Risk.NO_TRAVEL, "Wind of 45-54 mph with a load over 30,000 lb"
    elif wind == Risk.HIGH and load_lb > VERY_HEAVY_LOAD_LB and risk < Risk.SEVERE:
        risk, rule = Risk.SEVERE, "Wind of 35-44 mph with a load over 40,000 lb"

    return Assessment(risk=risk, wind=wind, rain=rain, snow=snow, load_rule=rule)
