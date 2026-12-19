"""Answer-blind Boolean selection over native UCHC occurrence trees."""
# === MODULE_BUILD ===
# id: english_inherited_selection
# module_name: inherited_selection
# module_kind: experiment
# owner: UCHC
# public_surface: Candidate, from_tree, candidates, reference_candidates, select, combinations, bits, NAMES, RULES
# === END MODULE_BUILD ===
# === CONTRACTS ===
# id: english_inherited_admission
# given: masked job, intact native geometry, Boolean permissions and support mode
# then: retain every supported frame satisfying the enabled inherited conditions
# === END CONTRACTS ===
from dataclasses import dataclass

import numpy as np

from .inheritance import METRICS, Policy, evaluate_inheritance, _observations, _Fields, _Intervals
from .swept_inference import _evaluate
from ucns.normal_grid import centered, sequence, star
from .triple_spin import MODES

NAMES = (*MODES, 'space_full', 'space_cold', 'space_untransported')
RULES = ('available', 'nonzero')
ALL = (1 << len(METRICS)) - 1


def bits(policy):
    if type(policy) is not Policy:
        raise TypeError('expected Policy')
    return sum(1 << i for i, name in enumerate(METRICS) if getattr(policy, name))


def _nonzero(name, value):
    if name == 'symmetry':
        # A reflection about the zero axis is still a nonidentity operation.
        return bool(value[-1]) or any(offset != 0 for offset in value[1])
    if name == 'space_support':
        # Transported heated intervals only. Cold and untransported are controls.
        return any(hi > lo for lo, hi in value[0])
    if name == 'phase':
        return bool(np.any(np.isfinite(value) & (value != 1+0j)))
    if name == 'interference':
        return bool(np.any(value != 0))
    if name in ('twist', 'curvature', 'orientation', 'radius', 'heat', 'chirality'):
        return any(x is not None and x != 0 for x in value)
    if name in ('ray_incidence', 'near_incidence', 'arity', 'depth'):
        return value != 0
    raise KeyError(name)


def _masks(inherited):
    present = active = 0
    for i, name in enumerate(METRICS):
        chain = inherited[name]
        if chain:
            present |= 1 << i
            if any(_nonzero(name, x) for _, x in chain):
                active |= 1 << i
    return present, active


@dataclass(frozen=True, slots=True)
class Candidate:
    available: int
    nonzero: int
    widths: tuple

    def admits(self, policy, *, rule, mode='signed'):
        if rule not in RULES:
            raise ValueError('expected available or nonzero')
        required = bits(policy)
        passed = self.available if rule == 'available' else self.nonzero
        return self.widths[NAMES.index(mode)] > 0 and passed & required == required


def from_tree(row, focus):
    """Read every terminal native occurrence of the masked candidate."""
    if row is None:
        return None
    word = row.root.children[-1].children[focus]
    terminals = tuple(node for node in word.walk() if not node.children)
    if not terminals:
        raise ValueError('nonempty native candidate required')
    present = active = ALL
    for child in terminals:
        p, a = _masks(child.inherited)
        present &= p
        active &= a
    return Candidate(present, active, (*row.coherent, *row.space))


def reference_candidates(job, maps, *, channel=None, samples=128, measurement_profile='native'):
    """Literal complete occurrence-tree reference for independent comparisons."""
    rows = evaluate_inheritance(job, maps, channel=channel, samples=samples,
                                measurement_profile=measurement_profile)
    return tuple(from_tree(row, len(job[3])) for row in rows)


def _local_masks(local):
    present = active = 0
    for i, name in enumerate(METRICS):
        if name in local:
            present |= 1 << i
            if _nonzero(name, local[name]):
                active |= 1 << i
    return present, active


def candidates(job, maps, *, channel=None, samples=128, measurement_profile='native'):
    """Fold exact inherited masks over all terminal paths after native evaluation.

    The complete native producers still execute center, siblings, definition,
    window, comparison and recursive interiors. Only measurement records outside
    the candidate's ancestry are omitted: no selection condition reads them.
    """
    if measurement_profile not in ('native', 'historical'):
        raise ValueError('expected native or historical measurements')
    if channel is not None and (type(channel) is not int or not 0 <= channel < 6):
        raise ValueError('invalid heat channel')
    project = sum if channel is None else lambda h: h[channel]
    space = _evaluate(job, maps, _Intervals, project, {})
    spin = _evaluate(job, maps, _Fields, project, dict(samples=samples))
    center, siblings, pool, left, right, _, _, _, spans = job
    native = measurement_profile == 'native'
    results = []
    for word, s, t, span_counts in zip(pool, space, spin, spans, strict=True):
        if s is None and t is None:
            results.append(None)
            continue
        widths, cells = s
        modes, field, views = t
        body = sequence((*left, word, *right))
        root = centered(center, star((*siblings, body)))
        a, b = span_counts[1]
        span = (a, 0, 0, b, 0, 0)

        def observation(frame, path, depth, heat):
            return _local_masks(_observations(frame, path, depth, heat, views,
                                              field, cells, maps, project, native))

        outer = observation(root, (), 0, None)
        definition = observation(body, (3,), 1, span)
        initial = tuple(a | b for a, b in zip(outer, definition, strict=True))

        def terminal_masks(frame, path, depth, inherited):
            local = observation(frame, path, depth, maps.unit(frame))
            carried = tuple(a | b for a, b in zip(inherited, local, strict=True))
            for i, spoke in enumerate(frame):
                if spoke.interior:
                    yield from terminal_masks(spoke.interior, (*path, i), depth+1, carried)
                else:
                    yield carried

        present = active = ALL
        for p, a in terminal_masks(word, (3, len(left)), 2, initial):
            present &= p
            active &= a
        results.append(Candidate(present, active, (*modes, *widths)))
    return tuple(results)


def select(job, maps, *, policy, rule, mode='signed', channel=None, samples=128, measurement_profile='native'):
    """Return native frames. Preserve absence, multiplicity and ambiguity."""
    if rule not in RULES or mode not in NAMES or type(policy) is not Policy:
        raise ValueError('invalid selection configuration')
    rows = candidates(job, maps, channel=channel, samples=samples,
                               measurement_profile=measurement_profile)
    return tuple(x for x, row in zip(job[2], rows, strict=True)
                 if row is not None and row.admits(policy, rule=rule, mode=mode))


def combinations(job, maps, *, mode='signed', channel=None, samples=128, measurement_profile='native'):
    """Yield (enabled bits, available frames, nonzero frames) for every subset.

    Uniform permissions commute across different metrics. Reusing an
    all-enabled tree is exact here, including when local values are zero.
    This does not apply to edge overrides or changes to the underlying field.
    """
    column = NAMES.index(mode)
    rows = candidates(job, maps, channel=channel, samples=samples,
                               measurement_profile=measurement_profile)
    supported = tuple((x, row) for x, row in zip(job[2], rows, strict=True)
                      if row is not None and row.widths[column] > 0)
    for required in range(ALL + 1):
        yield (required,
               tuple(x for x, r in supported if r.available & required == required),
               tuple(x for x, r in supported if r.nonzero & required == required))
