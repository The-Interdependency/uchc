# SPDX-License-Identifier: FSL-1.1-ALv2
"""Exact placement operations in an explicitly supplied Euclidean frame."""

from fractions import Fraction


def _exact(value):
    if type(value) not in (int, Fraction):
        raise TypeError("use integer or rational coordinates")
    return Fraction(value)


def _point(coordinates):
    point = tuple(map(_exact, coordinates))
    if not point:
        raise ValueError("a point needs a nonempty frame")
    return point


def definition_origins(origin, radius, directions):
    """Place supplied unit directions simultaneously at R/2 from the origin.

    This operation selects neither the directions nor the definitions.
    """
    p = _point(origin)
    half = _exact(radius) / 2
    if half <= 0:
        raise ValueError("R must be positive")
    result = []
    for coordinates in directions:
        direction = _point(coordinates)
        if len(direction) != len(p) or sum(x*x for x in direction) != 1:
            raise ValueError("each direction must be unit length in the origin frame")
        result.append(tuple(x + half*y for x, y in zip(p, direction)))
    return tuple(result)


def glyph_midpoint(positions):
    """Candidate midpoint: arithmetic mean of all supplied glyph occurrences.

    The caller supplies a common frame. Repeated occurrences each contribute.
    No affixiation law or conversion from intrinsic geometry is inferred.
    """
    points = tuple(map(_point, positions))
    if not points or any(len(p) != len(points[0]) for p in points):
        raise ValueError("nonempty glyph positions in the same frame required")
    return tuple(sum(axis) / len(points) for axis in zip(*points))
