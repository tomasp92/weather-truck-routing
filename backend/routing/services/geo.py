"""Small geometry helpers. Points are (lat, lon) in degrees, distances in miles."""

from bisect import bisect_left
from math import asin, cos, hypot, radians, sin, sqrt

Point = tuple[float, float]

EARTH_RADIUS_MI = 3958.8
MILES_PER_DEGREE = 69.0


def miles_between(a: Point, b: Point) -> float:
    """Straight-line distance over the Earth's surface (haversine formula)."""
    lat1, lon1, lat2, lon2 = map(radians, (*a, *b))
    h = sin((lat2 - lat1) / 2) ** 2 + cos(lat1) * cos(lat2) * sin((lon2 - lon1) / 2) ** 2
    return 2 * EARTH_RADIUS_MI * asin(sqrt(h))


def cumulative_miles(points: list[Point]) -> list[float]:
    total, result = 0.0, [0.0]
    for a, b in zip(points, points[1:]):
        total += miles_between(a, b)
        result.append(total)
    return result


def interpolate(x: float, xs: list[float], ys: list[float]) -> float:
    """Piecewise-linear lookup of y at x. xs must be sorted."""
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]
    i = bisect_left(xs, x)
    span = xs[i] - xs[i - 1]
    ratio = (x - xs[i - 1]) / span if span else 0
    return ys[i - 1] + ratio * (ys[i] - ys[i - 1])


def offset_midpoint(a: Point, b: Point, ratio: float) -> Point:
    """A point beside the middle of a-b, at `ratio` of its length to one side."""
    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    scale = cos(radians(mid[0]))
    dy, dx = b[0] - a[0], (b[1] - a[1]) * scale
    return (mid[0] + dx * ratio, mid[1] - dy * ratio / scale)


def simplify(points: list[Point], tolerance: float) -> list[Point]:
    """Douglas-Peucker, iterative. The tolerance is in degrees."""
    if len(points) < 3:
        return list(points)
    keep = {0, len(points) - 1}
    stack = [(0, len(points) - 1)]
    while stack:
        start, end = stack.pop()
        (y1, x1), (y2, x2) = points[start], points[end]
        dy, dx = y2 - y1, x2 - x1
        length = hypot(dx, dy)
        worst, index = 0.0, 0
        for i in range(start + 1, end):
            y, x = points[i]
            if length:
                distance = abs(dy * (x - x1) - dx * (y - y1)) / length
            else:
                distance = hypot(x - x1, y - y1)
            if distance > worst:
                worst, index = distance, i
        if worst > tolerance:
            keep.add(index)
            stack += [(start, index), (index, end)]
    return [points[i] for i in sorted(keep)]


def decode_polyline(encoded: str, precision: int = 6) -> list[Point]:
    points, lat, lon, i = [], 0, 0, 0
    factor = 10**precision

    def read() -> int:
        nonlocal i
        shift = value = 0
        while True:
            byte = ord(encoded[i]) - 63
            i += 1
            value |= (byte & 0x1F) << shift
            shift += 5
            if byte < 0x20:
                return ~(value >> 1) if value & 1 else value >> 1

    while i < len(encoded):
        lat += read()
        lon += read()
        points.append((lat / factor, lon / factor))
    return points
