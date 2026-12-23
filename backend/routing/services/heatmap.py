"""Risk on a grid around the routes, for every hour from 0 to 48 after departure."""

from datetime import datetime, timedelta
from math import cos, hypot, radians

from routing import adapters

from .forecast import get_forecast
from .geo import MILES_PER_DEGREE, Point
from .risk import assess

HOURS = 48
CORRIDOR_MILES = 30
GRID_SIZES = (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.8, 1.0, 1.5, 2.0)  # degrees of latitude


def max_cells() -> int:
    """Leaves room for the plan, which is requested right before the heatmap."""
    return adapters.WEATHER_PROVIDER.points_per_minute // 4


def corridor_grid(routes: list[list[Point]]) -> tuple[list[Point], float, float]:
    """The finest grid covering the corridor within max_cells().

    Returns the cell centres and the cell height and width in degrees. Columns
    are widened by the latitude so that cells look square on the map.
    """
    track = [point for route in routes for point in _densify(route)]
    average_latitude = sum(lat for lat, _ in track) / len(track)
    width_per_height = 1 / cos(radians(average_latitude))
    for height in GRID_SIZES:
        width = height * width_per_height
        cells = _cells_near(track, height, width)
        if len(cells) <= max_cells():
            break
    centres = [(round(row * height, 4), round(col * width, 4)) for row, col in sorted(cells)]
    return centres, height, width


def _cells_near(track: list[Point], height: float, width: float) -> set[tuple[int, int]]:
    """The (row, column) of every cell within CORRIDOR_MILES of the track."""
    radius = max(1, round(CORRIDOR_MILES / MILES_PER_DEGREE / height))  # in cells
    offsets = [
        (rows, cols)
        for rows in range(-radius, radius + 1)
        for cols in range(-radius, radius + 1)
        if hypot(rows, cols) <= radius
    ]
    track_cells = {(round(lat / height), round(lon / width)) for lat, lon in track}
    return {(row + rows, col + cols) for row, col in track_cells for rows, cols in offsets}


def _densify(route: list[Point], step: float = 0.05) -> list[Point]:
    """Fill long straight stretches so that the corridor has no gaps."""
    points = [tuple(route[0])]
    for (lat1, lon1), (lat2, lon2) in zip(route, route[1:]):
        count = max(1, int(max(abs(lat2 - lat1), abs(lon2 - lon1)) / step))
        points += [
            (lat1 + (lat2 - lat1) * k / count, lon1 + (lon2 - lon1) * k / count)
            for k in range(1, count + 1)
        ]
    return points


def build_heatmap(routes: list[list[Point]], departure: datetime, load_lb: float) -> dict:
    centres, height, width = corridor_grid(routes)
    times = [departure + timedelta(hours=h) for h in range(HOURS + 1)]
    forecast = get_forecast(centres, times[0], times[-1])

    cells = []
    for centre in centres:
        weather = [forecast.at(centre, when) for when in times]
        cells.append(
            {
                "lat": centre[0],
                "lon": centre[1],
                # One risk level per hour; null means no forecast.
                "risk": [None if w is None else int(assess(w, load_lb).risk) for w in weather],
            }
        )
    return {"cell_height": round(height, 4), "cell_width": round(width, 4), "cells": cells}
