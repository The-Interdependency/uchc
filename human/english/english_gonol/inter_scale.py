"""Blank proposals across glyph, run, local span, definition and centered star."""
# === MODULE_BUILD ===
# id: english_inter_scale
# module_kind: inference
# public_surface: evaluate
# === END MODULE_BUILD ===
# === CONTRACTS ===
# id: english_inter_scale_focus
# given: intact siblings and sides, a center and candidate pool
# then: reconstruct the missing path anew, recording native landings by depth
# === END CONTRACTS ===
from collections import Counter
from fractions import Fraction
from math import log, log1p, log2

from ucns.inter_scale import attention, centered_focus
from ucns.normal_grid import sequence

GATES = ('span', 'gloss', 'star', 'chain', 'rigidspan', 'rigidgloss', 'rigidstar', 'rigidchain')


def radial_scale(carried, actual):
    """Return actual/carried, its reciprocal and signed log2 displacement.

    Positive rational radii compose by multiplication across nested frames.
    Zero has no invertible scale. Never substitute epsilon for an origin.
    """
    if carried < 0 or actual < 0:
        raise ValueError('negative radius')
    if not carried or not actual:
        return None
    ratio = Fraction(actual) / Fraction(carried)
    n, d = ratio.as_integer_ratio()
    hi, lo = max(n, d), min(n, d)
    # Preserve tiny differences near unity and avoid float overflow far away.
    bits = log1p((hi - lo) / lo) / log(2) if hi < 2 * lo else log2(hi) - log2(lo)
    return ratio, 1 / ratio, bits if n >= d else -bits


def _observe(stats, name, joint):
    # Diagnostics only. No partial landing admits an operand.
    a, b = joint.carried, joint.actual
    scale = radial_scale(a.radius, b.radius)
    if scale is None:
        label = 'both_zero' if a.radius == b.radius else (
            'actual_zero' if a.radius else 'carried_zero')
    else:
        forward, reverse, bits = scale
        label = f'actual/carried={forward},carried/actual={reverse},log2={bits:.16g}'
    stats[f'{name}_scale_{label}'] += 1
    if a.radius != b.radius:
        reason = 'radius'
    elif a.turn != b.turn:
        reason = 'turn'
    elif tuple(k for k,_ in a.vector) != tuple(k for k,_ in b.vector):
        reason = 'support'
    elif a.vector != b.vector:
        reason = 'normal'
    else:
        reason = 'closed'
    stats[name+'_'+reason] += 1


def evaluate(job):
    center, siblings, pool, left, right, near_left, near_right = job
    place = centered_focus(center, siblings)
    stats = Counter()
    results = []
    for x in pool:
        window = sequence((*near_left, x, *near_right))
        definition = sequence((*left, x, *right))
        hits = []
        for _, landing in attention(window, (len(near_left),)):
            _observe(stats, 'span', landing)
            if landing.rigid == landing.actual:
                hits.append('rigidspan')
            if landing.closed:
                hits.append('span')
        for depth, landing in place(definition, (len(left),)):
            name = 'star' if depth == 0 else 'gloss'
            _observe(stats, name, landing)
            if landing.rigid == landing.actual:
                hits.append('rigid'+name)
            if landing.closed:
                hits.append(name)
        if 'rigidstar' in hits and 'rigidgloss' in hits:
            hits.append('rigidchain')
        if 'star' in hits and 'gloss' in hits:
            hits.append('chain')
        results.append(tuple(dict.fromkeys(hits)))
    return results, stats
