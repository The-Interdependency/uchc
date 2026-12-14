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


def glyph_midpoint(positions):
    """Candidate midpoint: arithmetic mean of all supplied glyph occurrences.

    The caller supplies a common frame. Repeated occurrences each contribute.
    No affixiation law or conversion from intrinsic geometry is inferred.
    """
    points = tuple(map(_point, positions))
    if not points or any(len(p) != len(points[0]) for p in points):
        raise ValueError("nonempty glyph positions in the same frame required")
    return tuple(sum(axis) / len(points) for axis in zip(*points))
