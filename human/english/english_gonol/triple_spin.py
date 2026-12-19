"""Three source-bound English carriers on identical native SPACE configurations."""
# === MODULE_BUILD ===
# id: english_triple_spin
# module_name: triple_spin
# module_kind: experiment
# public_surface: CoherentTriple, MODES
# === END MODULE_BUILD ===
# === CONTRACTS ===
# id: coherent_english
# given: identical closed recursive occurrences, heat and three admitted carriers
# then: reconstruct each bearing grid and interfere native complex fields before support
# === END CONTRACTS ===
from fractions import Fraction
from functools import lru_cache
from importlib.resources import files
import json
import random

from ucns.native_sweep import ComplexSweep, NestedSweep
from ucns.normal_grid import read, sequence

from . import clockwise, widdershins
from .lexical_grid import TURNS

MODES = ('signed', 'definition', 'locked', 'cold', 'coarse',
         'angular', 'log', 'reciprocal', 'incident', 'near', 'even', 'clockwise',
         'widdershins', 'joint')


@lru_cache(maxsize=32)
def tables(seed=None):
    """Fixed inventory and within-frequency-rank permutations; SPACE stays zero."""
    layouts = [TURNS, *({c: Fraction(i, len(order)) for i, c in enumerate(order)}
                        for order in (clockwise.CLOCKWISE, widdershins.CLOCKWISE))]
    names = list(TURNS)
    permutation = dict(zip(names, names))
    if seed is not None:
        rows = json.loads(files('english_gonol.data').joinpath('frequency_even_235.json').read_bytes())['rows']
        rank = [bytes.fromhex(k).decode() for k, a, b, _ in
                sorted(rows, key=lambda row: (-(row[1]+row[2]), bytes.fromhex(row[0])))
                if k != '20']
        rng = random.Random(seed)
        for i in range(0, len(rank), 10):
            stratum = rank[i:i+10]
            order = stratum.copy()
            rng.shuffle(order)
            permutation.update(zip(stratum, order))
    forward = tuple({TURNS[c]: layout[permutation[c]] for c in names} for layout in layouts)
    inverse = tuple({v: k for k, v in table.items()} for table in forward)
    if any(len(t) != len(TURNS) or t[Fraction()] != 0 for t in (*forward, *inverse)):
        raise ValueError('nonbijective or detached SPACE layout')
    return (*forward, *inverse)


@lru_cache(maxsize=32768)
def rebuild(frame, view, seed=None):
    """Transport local turns recovered by the native inverse; no surface labels."""
    kind, parts = read(frame)
    if kind != 'sequence':
        raise ValueError(kind)
    table = tables(seed)[view]

    def build(items):
        return sequence(table.get(x, x) if isinstance(x, Fraction)
                        else build(x) for x in items)
    return build(parts)


class CoherentTriple(NestedSweep):
    """Each view has the same occurrence-local joint draws and attached heat."""
    def __init__(self, center, siblings, counts, *, layout_seed=None, samples=128):
        self.layout_seed = layout_seed
        self.views = []
        for v in range(3):
            move = lambda f, v=v: rebuild(f, v, layout_seed)
            self.views.append(ComplexSweep((move(center[0]), center[1]),
                [(move(s), n) for s, n in siblings],
                lambda frame, v=v: counts(rebuild(frame, v+3, layout_seed)),
                samples=samples, ray_tolerance=Fraction(1, len(TURNS))))

    def paths(self, x, sides, heat, window, whole, *, positions):
        return ComplexSweep.interfere(*self.fields(x, sides, heat, window, whole,
                                                    positions=positions))

    def fields(self, x, sides, heat, window, whole, *, positions):
        """Keep native carrier operands available before support is measured."""
        fields = []
        for v, view in enumerate(self.views):
            def move(parts):
                return tuple(rebuild(f, v, self.layout_seed) for f in parts)
            fields.append(view.paths(rebuild(x, v, self.layout_seed), move(sides), heat,
                (move(window[0]), *window[1:]), (move(whole[0]), *whole[1:]),
                positions=positions))
        return tuple(fields)
