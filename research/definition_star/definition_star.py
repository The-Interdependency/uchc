# SPDX-License-Identifier: FSL-1.1-ALv2
"""Simultaneous finite definition stars with an exact R/2 radial constraint.

The saved experimental orthogonal star supplies one normal per whole
definition. In this version each normal has a geometric spoke of length R/2
from the head's origin, and the marks of that definition are translated by
that spoke. This changes the same products that carry the definition, not a
display or a receipt. Neither textual definitions nor the participant
partition are carried beside the geometry.
"""
from fractions import Fraction as F
from math import isqrt

from ucns import origin_lines as u

from . import _definition_star_basis as basis


def _need(ok, message):
    if not ok:
        raise ValueError(message)


def _matrix(n, entry):
    return tuple(tuple(entry(i, j) for j in range(n)) for i in range(n))


def _translate(products, which, sign):
    """Move each selected mark by the corresponding directed spoke."""
    K, B, C = products
    n = len(K)
    return (
        K,
        _matrix(n, lambda i, j: B[i][j] + sign*K[i][which[j]] if j in which else B[i][j]),
        _matrix(n, lambda i, j: C[i][j]
                + (sign*B[which[i]][j] if i in which else 0)
                + (sign*B[which[j]][i] if j in which else 0)
                + (K[which[i]][which[j]] if i in which and j in which else 0)),
    )


def definition_star(word, *definitions, radius):
    """Couple supplied closed definitions at a common exact distance R/2.

    The return is three product blocks, with no source spelling or grouping
    supplied to the inverse. Orthogonal spokes are an experimental choice;
    this constructor does not choose which definitions a word has.
    """
    if type(radius) not in (F, int) or radius <= 0:
        raise ValueError("R must be positive and exact")
    half = F(radius) / 2
    parts = (word, *definitions)
    K, B, C = basis.star(*parts)
    m = len(definitions)
    n = len(K)
    labels = tuple(a for a, g in enumerate(parts) for _ in range(len(g[0])))
    d = basis._scale(m)
    turns = tuple(map(u.exit_turn, parts))

    def k(i, j):
        if i < n and j < n:
            return K[i][j]
        if i >= n and j >= n:
            return half*half if i == j else F(0)
        normal, row = (i-n+1, j) if i >= n else (j-n+1, i)
        return half*d if labels[row] in (0, normal) else F(0)

    def b(i, j):
        if j >= n:
            return F(0)
        if i < n:
            return B[i][j]
        a, s = labels[j], i-n+1
        if a == 0:
            return -half*turns[s]/d
        return half*turns[0]/d if a == s else F(0)

    augmented = (_matrix(n+m, k), _matrix(n+m, b),
                 _matrix(n+m, lambda i, j: C[i][j] if i < n and j < n else F(0)))
    return _translate(augmented, {i:n+a-1 for i,a in enumerate(labels) if a}, 1)


def _rational_root(squared):
    squared = F(squared)
    _need(squared > 0, "spoke must have positive length")
    a, b = isqrt(squared.numerator), isqrt(squared.denominator)
    _need(a*a == squared.numerator and b*b == squared.denominator,
          "spoke length is not exact rational")
    return F(a, b)


def read_definition_star(products):
    """Read head, closed definition geometries and R from the star alone.

    Definition enumeration is unphysical. Shuffling all paired rows and
    columns does not change the meaning. A malformed or unorientable
    single-spoke star is refused instead of borrowing an answer from text.
    """
    n = u.check_shape(products)
    K, B, C = products
    spokes = tuple(i for i in range(n) if C[i][i] == 0)
    body = tuple(i for i in range(n) if i not in spokes)
    m = len(spokes)
    _need(m > 0 and len(body) >= 2, "star needs spokes, a word and a definition")
    half = _rational_root(K[spokes[0]][spokes[0]])
    d = basis._scale(m)
    _need(all(K[s][t] == (half*half if s == t else 0) for s in spokes for t in spokes),
          "spoke lengths differ or spokes are not orthogonal")
    _need(all(B[i][s] == C[i][s] == 0 for s in spokes for i in range(n)),
          "spoke is not an origin displacement")
    _need(all(K[i][s] in (0, d*half) for i in body for s in spokes),
          "invalid spoke incidence")

    def open_as(hub, leaves):
        _need(hub and all(leaves), "a participant has no geometry")
        pos = {i:j for j,i in enumerate(body)}
        moved = {i:s for group,s in zip(leaves,spokes) for i in group}
        original = _translate(products, moved, -1)
        reduced = tuple(tuple(tuple(A[i][j] for j in body) for i in body)
                        for A in original)
        word, arms = basis._remove(reduced, [pos[i] for i in hub],
                                   [[pos[i] for i in arm] for arm in leaves])
        root_turn = u.exit_turn(word)
        for s,arm in zip(spokes,arms):
            z = u.exit_turn(arm)
            _need(all(original[1][s][i] == -half*z/d for i in hub),
                  "incompatible head and spoke geometry")
            _need(all(original[1][s][i] == (half*root_turn/d if moved[i] == s else 0)
                      for i in moved), "incompatible definition and spoke geometry")
        return word, arms, 2*half

    if m > 1:
        support = {i:tuple(s for s in spokes if K[i][s] > 0) for i in body}
        _need(all(len(S) in (1,m) for S in support.values()), "incomplete star")
        hub = tuple(i for i in body if len(support[i]) == m)
        leaves = tuple(tuple(i for i in body if support[i] == (s,)) for s in spokes)
        return open_as(hub, leaves)

    s = spokes[0]
    _need(all(K[i][s] == d*half for i in body), "detached single spoke")
    low = min(K[i][j] for i in body for j in body)
    a = tuple(i for i in body if K[body[0]][i] > low)
    b = tuple(i for i in body if i not in a)
    answers = []
    for hub, arm in ((a, b), (b, a)):
        try:
            answers.append(open_as(hub, (arm,)))
        except ValueError:
            continue
    _need(len(answers) == 1, "single spoke requires a unique orientation")
    return answers[0]
