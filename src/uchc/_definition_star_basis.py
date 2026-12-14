# SPDX-License-Identifier: FSL-1.1-ALv2
"""Experimental finite definition star for UCNS origin lines.

From the UCNS checkout (merged PR 261), run
    PYTHONPATH=src python /path/to/definition_star.py
or install that checkout and run this file with Python 3.10 or later.

star(word, *definitions) accepts nonempty UCNS origin-line geometries.
open_star(products) returns the head and the unordered family of definitions.
The word's local frame is given, with its participation point taken as zero.
The example glosses are supplied by the caller. No lexicon is inferred.
Repeated words in separate stars do not yet share a single geometric identity.

Each spoke adds one unit normal orthogonal to the old spaces and to every
other spoke. Its direction coefficient is d for both the head and that
definition. Its mark coefficients are -T_definition/d at the head and
+T_head/d at the definition. T is the exact unwrapped terminal turn.
In addition, the word's marks move by minus the sum of the definition
marks in their original, mutually perpendicular spaces. Thus intermediate
marks contribute even when the terminal turns coincide. Only the resulting
three Gram blocks survive. The common coefficient d is the smallest
span of a stack with the same number of participants, a choice for comparison.
These choices are experimental. They do not establish that every different
interior produces a distinct restriction to the head. The full products
are needed for recovery. A single spoke must have a unique orientation.
"""
from fractions import Fraction as F
from ucns import origin_lines as u


def _need(condition, message):
    if not condition:
        raise ValueError(message)


def _matrix(n, entry):
    return tuple(tuple(entry(i, j) for j in range(n)) for i in range(n))


def _scale(n):
    return F(1, 2 ** (n + 1))


def star(word, *definitions):
    """One orthogonal sum with one added shared direction per definition."""
    parts = (word,) + definitions
    m = len(definitions)
    _need(m >= 1, "at least one definition required")
    for part in parts:
        _need(len(part[0]) and min(map(min, part[0])) > 0, "nonempty ordinary closure required")
        u.observe(part)
    turns = [u.exit_turn(g) for g in parts]

    d = _scale(m)
    # Rows of coefficients in the mutually perpendicular new directions.
    directions = [(d,) * m]
    marks = [tuple(-turn / d for turn in turns[1:])]
    for i in range(m):
        directions.append(tuple(d if j == i else F(0) for j in range(m)))
        marks.append(tuple(turns[0] / d if j == i else F(0) for j in range(m)))
    rows = [(a, i) for a, part in enumerate(parts) for i in range(len(part[0]))]

    # For S_i = sum of marks of definition i, the contractions with U and V
    # are row sums of that definition's B and C. No coordinates are stored.
    along_u = [tuple(map(sum, g[1])) for g in parts]
    along_v = [tuple(map(sum, g[2])) for g in parts]
    total = sum(sum(row) for row in along_v[1:])

    def block(k, x, y):
        gain = _matrix(m + 1, lambda a, b: sum(s*t for s, t in zip(x[a], y[b])))

        def product(i, j):
            a, r = rows[i]
            b, c = rows[j]
            value = (parts[a][k][r][c] if a == b else F(0)) + gain[a][b]
            if k == 1 and a and not b:
                value -= along_u[a][r]
            elif k == 2:
                if not a and not b:
                    value += total
                elif a and not b:
                    value -= along_v[a][r]
                elif b and not a:
                    value -= along_v[b][c]
            return value

        return _matrix(len(rows), product)

    result = block(0, directions, directions), block(1, directions, marks), block(2, marks, marks)
    if m == 1:
        open_star(result)  # An unoriented pair is outside this profile.
    return result


def open_star(products):
    """Undo a finite star using only K, B, C. Input pair order is immaterial."""
    K, B, C = products
    n = len(K)
    _need(n >= 2 and all(len(A) == n and all(len(r) == n for r in A)
                         for A in products), "three nonempty square blocks required")
    _need(all(type(x) in (F, int) for A in products for r in A for x in r),
          "use exact rational products")
    all_rows = set(range(n))
    hub = {i for i in all_rows if min(K[i]) > 0}
    _need(hub, "missing common participant")
    if hub == all_rows:
        # K finds the two sides. Keep only a uniquely reversible orientation.
        low = min(map(min, K))
        a = {j for j in all_rows if K[0][j] > low}
        b = all_rows - a
        _need(a and b, "no single-spoke split")
        choices = []
        for center, arm in ((a, b), (b, a)):
            try:
                choices.append(_remove(products, center, [arm]))
            except ValueError:
                continue
        _need(len(choices) == 1, "single spoke requires a unique orientation")
        return choices[0]
    else:
        remaining = all_rows - hub
        leaves = []
        while remaining:
            i = min(remaining)
            group = {j for j in remaining if K[i][j] > 0}
            _need(i in group, "invalid direction norm")
            leaves.append(group)
            remaining -= group
    return _remove(products, hub, leaves)


def _remove(products, hub, leaves):
    K, B, C = products
    hub = sorted(hub)
    leaves = [sorted(arm) for arm in leaves]
    m = len(leaves)
    d2 = _scale(m)**2
    t = B[hub[0]][leaves[0][0]]

    def local(group, offsets):
        g = tuple(tuple(tuple(A[i][j] - off for j in group) for i in group)
                  for A, off in zip(products, offsets))
        u.observe(g)
        return g

    arms = tuple(local(arm, (d2, t, t*t/d2)) for arm in leaves)
    turns = [u.exit_turn(g) for g in arms]
    total = sum(sum(row) for g in arms for row in g[2])
    word = local(hub, (m*d2, -sum(turns), total + sum(z*z for z in turns)/d2))
    _need(u.exit_turn(word) == t, "inconsistent word turn")
    for arm, g, z in zip(leaves, arms, turns):
        for r, j in enumerate(arm):
            b = -z - sum(g[1][r])
            c = -z*t/d2 - sum(g[2][r])
            for i in hub:
                _need(K[i][j] == K[j][i] == d2 and C[i][j] == C[j][i] == c
                      and B[i][j] == t and B[j][i] == b, "inconsistent spoke")
    for a, one in enumerate(leaves):
        for other in leaves[a+1:]:
            _need(all(A[i][j] == A[j][i] == 0 for i in one for j in other for A in products),
                  "definition spaces are not orthogonal")
    return word, arms
