"""Answer-blind Boolean selection over native UCHC occurrence trees."""
# === MODULE_BUILD ===
# id: english_inherited_selection
# module_name: inherited_selection
# module_kind: experiment
# owner: UCHC
# public_surface: Candidate, from_tree, candidates, select, bits, NAMES, RULES
# === END MODULE_BUILD ===
# === CONTRACTS ===
# id: english_inherited_admission
# given: masked job, intact native geometry, Boolean permissions and support mode
# then: retain every supported frame satisfying the enabled inherited conditions
# === END CONTRACTS ===
from dataclasses import dataclass

import numpy as np

from .inheritance import METRICS, Policy, evaluate_inheritance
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
        return bool(np.any(value != 1+0j))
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
    """Read the terminal children of the masked word on the active definition."""
    if row is None:
        return None
    word = row.root.children[-1].children[focus]
    if not word.children or any(x.children for x in word.children):
        raise ValueError('English primitive spelling required')
    present = active = ALL
    for child in word.children:
        p, a = _masks(child.inherited)
        present &= p
        active &= a
    return Candidate(present, active, (*row.coherent, *row.space))


def candidates(job, maps, *, channel=None, samples=128):
    """Compute both masks once, without reading labels or changing spin."""
    rows = evaluate_inheritance(job, maps, channel=channel, samples=samples)
    return tuple(from_tree(row, len(job[3])) for row in rows)


def select(job, maps, *, policy, rule, mode='signed', channel=None, samples=128):
    """Return native frames. Preserve absence, multiplicity and ambiguity."""
    if rule not in RULES or mode not in NAMES or type(policy) is not Policy:
        raise ValueError('invalid selection configuration')
    rows = candidates(job, maps, channel=channel, samples=samples)
    return tuple(x for x, row in zip(job[2], rows, strict=True)
                 if row is not None and row.admits(policy, rule=rule, mode=mode))


def combinations(job, maps, *, mode='signed', channel=None, samples=128):
    """Yield (enabled bits, available frames, nonzero frames) for every subset.

    Uniform permissions commute across different metrics. Reusing an
    all-enabled tree is exact here, including when local values are zero.
    This does not apply to edge overrides or changes to the underlying field.
    """
    column = NAMES.index(mode)
    rows = candidates(job, maps, channel=channel, samples=samples)
    supported = tuple((x, row) for x, row in zip(job[2], rows, strict=True)
                      if row is not None and row.widths[column] > 0)
    for required in range(ALL + 1):
        yield (required,
               tuple(x for x, r in supported if r.available & required == required),
               tuple(x for x, r in supported if r.nonzero & required == required))
