import pytest

from routing.services.geo import (
    decode_polyline,
    interpolate,
    miles_between,
    offset_midpoint,
    simplify,
)


def test_miles_between_chicago_and_denver():
    assert miles_between((41.8781, -87.6298), (39.7392, -104.9903)) == pytest.approx(919, abs=3)


def test_interpolate_and_clamp():
    xs, ys = [0, 10, 20], [0, 100, 400]
    assert interpolate(5, xs, ys) == 50
    assert interpolate(15, xs, ys) == 250
    assert interpolate(-1, xs, ys) == 0
    assert interpolate(99, xs, ys) == 400


def test_simplify_drops_only_redundant_points():
    line = [(0, 0), (0, 1), (0, 2), (1, 2)]
    assert simplify(line, 0.01) == [(0, 0), (0, 2), (1, 2)]


def test_decode_polyline_reference_example():
    # Example from Google's documentation of the format.
    assert decode_polyline("_p~iF~ps|U_ulLnnqC_mqNvxq`@", precision=5) == [
        (38.5, -120.2),
        (40.7, -120.95),
        (43.252, -126.453),
    ]


def test_offset_midpoint_goes_to_opposite_sides():
    a, b = (40.0, -100.0), (40.0, -90.0)
    left, right = offset_midpoint(a, b, 0.1), offset_midpoint(a, b, -0.1)
    assert left[0] > 40 > right[0]
    assert left[1] == pytest.approx(-95) == right[1]
