"""Opt-in inheritance of native English measurements, scoped to occurrences."""
# === MODULE_BUILD ===
# id: english_boolean_inheritance
# module_name: inheritance
# module_kind: experiment
# owner: UCHC
# public_surface: Policy, Occurrence, evaluate_inheritance, METRICS
# === END MODULE_BUILD ===
# === CONTRACTS ===
# id: boolean_metric_inheritance
# given: a masked job, native heat maps and strict Boolean permissions
# then: pass parent measurements along enabled edges, preserving local values
# === END CONTRACTS ===
from dataclasses import dataclass, fields
from fractions import Fraction
from types import MappingProxyType

import numpy as np
from ucns.native_sweep import ComplexSweep, SpaceSweep, _carry, _space_cells
from ucns.normal_grid import centered, sequence, star
from ucns.ray_incidence import incidence
from ucns.shape import _leaf

from .joint_inference import _local_heat
from .lexical_grid import TURNS
from .swept_inference import _evaluate
from .triple_spin import CoherentTriple


@dataclass(frozen=True, slots=True, kw_only=True)
class Policy:
    heat: bool = True
    orientation: bool = True
    phase: bool = True
    chirality: bool = True
    radius: bool = True
    twist: bool = True
    ray_incidence: bool = True
    near_incidence: bool = True
    interference: bool = True
    space_support: bool = True
    arity: bool = True
    depth: bool = True
    curvature: bool = True
    symmetry: bool = True

    def __post_init__(self):
        for field in fields(self):
            if type(getattr(self, field.name)) is not bool:
                raise TypeError(f'{field.name} requires bool')


METRICS = tuple(field.name for field in fields(Policy))


@dataclass(frozen=True, slots=True, eq=False)
class Occurrence:
    path: tuple
    geometry: tuple
    local: MappingProxyType
    inherited: MappingProxyType
    children: tuple

    def carries(self, name):
        """True if at least one enclosing measurement reached this occurrence."""
        return bool(self.inherited[name])

    def walk(self):
        yield self
        for child in self.children:
            yield from child.walk()


def _pass(parent, policy):
    if type(policy) is not Policy:
        raise TypeError('expected Policy')
    out = {}
    for name in METRICS:
        values = ()
        if getattr(policy, name):
            values = parent.inherited[name]
            if name in parent.local:
                values = (*values, (parent.path, parent.local[name]))
        out[name] = values
    return MappingProxyType(out)


def _readonly(a):
    a.setflags(write=False)
    return a


def _structure(frame, depth):
    # Same local diagnostics as UCNS shape.inspect, without inventing a
    # comparison partner. An unordered star has no ordered exit or walk.
    shape = _leaf(frame)
    turns = tuple(s.turn for s in frame)
    local = dict(orientation=turns, radius=tuple(s.radius for s in frame),
                 arity=sum(s.radius != 0 for s in frame), depth=depth,
                 symmetry=MappingProxyType(shape['symmetry']))
    if shape['handedness']:
        local['chirality'] = shape['handedness']
    walk = shape['walk']
    if walk is not None:
        if len(turns) > 1:
            exact, near = incidence(turns[-1], turns[:-1], Fraction(1, len(TURNS)))
            local.update(ray_incidence=exact, near_incidence=near)
        for key, source in [('twist', 'dihedrals'), ('curvature', 'bends')]:
            angles = walk[source]
            if np.isfinite(angles).any():
                local[key] = tuple(float(a) if np.isfinite(a) else None for a in angles)
    return local


class _Intervals(SpaceSweep):
    def _widths(self, charts, window, whole):
        # Keep chart sets before intersection. Delegate the original widths.
        cells = []
        for rows, offset in charts:
            full, cold = _space_cells(rows)
            cells.append((tuple(_carry(full, -offset)), tuple(_carry(cold, -offset)),
                          tuple(full)))
        return super()._widths(charts, window, whole), tuple(cells)


class _Fields(CoherentTriple):
    def paths(self, *args, **kwargs):
        operands = self.fields(*args, **kwargs)
        original = ComplexSweep.interfere(*operands)
        # Preserve the native sum before sign, all-chart reduction or averaging.
        combined = np.stack(operands).sum(0)
        return original, _readonly(combined), self.views[0]


@dataclass(frozen=True, slots=True, eq=False)
class Evaluation:
    root: Occurrence
    coherent: tuple
    space: tuple
    chart_cells: tuple
    field: np.ndarray


def _tree(job, maps, index, view, field, cells, policy, edges):
    center, siblings, pool, left, right, _, _, exposures, spans = job
    parts = (*left, pool[index], *right)
    definition = sequence(parts)
    root = centered(center, star((*siblings, definition)))
    a, b = spans[index][1]
    span = (a, 0, 0, b, 0, 0)
    seen = set()

    def build(frame, path, depth, heat, parent=None, spoke=None):
        if parent is None:
            incoming = MappingProxyType(dict.fromkeys(METRICS, ()))
        else:
            seen.add(path)
            incoming = _pass(parent, edges.get(path, policy))
        if frame:
            local = _structure(frame, depth)
        else:
            local = dict(orientation=spoke.turn, radius=spoke.radius,
                         arity=0, depth=depth)
        if heat is not None:
            local['heat'] = tuple(heat)
        if path == () or path == (3,):
            # ComplexSweep uses window, body, star. SPACE uses star last.
            col = 2 if not path else 1
            local.update(interference=field[:, col], space_support=cells[-1 if not path else -2],
                         phase=view.root if not path else view.parent)
        elif frame:
            local['phase'] = view.cache[path, frame][0]
        else:
            local['phase'] = view._rotor(path)
        local['phase'] = _readonly(local['phase'])
        node = Occurrence(path, frame or spoke, MappingProxyType(local), incoming, ())
        if not path:
            # Native slot order is independent of the centered star's sort.
            # Never key equal siblings by their spelling or by frame equality.
            children = [build(center, (1,), 1, maps.center(center), node)]
            children.extend(build(s, (2, i), 1, n, node)
                            for i, (s, n) in enumerate(zip(siblings, exposures, strict=True)))
            children.append(build(definition, (3,), 1, span, node))
        else:
            children = [build(s.interior, (*path, i), depth+1, n, node, s)
                        for i, (s, n) in enumerate(zip(frame, _local_heat(frame, maps),
                                                       strict=True))]
        return Occurrence(path, node.geometry, node.local, incoming, tuple(children))

    result = build(root, (), 0, None)
    if edges.keys() - seen:
        raise ValueError('edge outside candidate geometry')
    return result


def evaluate_inheritance(job, maps, *, policy=Policy(), edges=None, samples=128,
                         channel=None):
    """Canonical #70 job. Choose aggregate or one zero-based heat coordinate.

    edges maps child slot paths to complete replacement policies. Each result
    is a separate occurrence tree. Missing comparison operands stay None.
    """
    if type(policy) is not Policy:
        raise TypeError('expected Policy')
    edges = {} if edges is None else dict(edges)
    for path, override in edges.items():
        if (type(path) is not tuple or not path or
                any(type(i) is not int or i < 0 for i in path) or type(override) is not Policy):
            raise ValueError('invalid occurrence edge')
    if channel is not None and (type(channel) is not int or not 0 <= channel < 6):
        raise ValueError('invalid heat channel')
    project = sum if channel is None else lambda h: h[channel]
    space = _evaluate(job, maps, _Intervals, project, {})
    spin = _evaluate(job, maps, _Fields, project, dict(samples=samples))
    results = []
    for i, (s, t) in enumerate(zip(space, spin, strict=True)):
        if s is None and t is None:
            results.append(None)
            continue
        widths, cells = s
        modes, field, view = t
        root = _tree(job, maps, i, view, field, cells, policy, edges)
        results.append(Evaluation(root, modes, widths, cells, field))
    return results
