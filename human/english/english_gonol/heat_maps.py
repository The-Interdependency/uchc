"""Read simultaneous EWT and written GUM multiplicities for native frames."""
# === MODULE_BUILD ===
# id: english_heat_maps
#   module_name: heat_maps
#   module_kind: adapter
#   summary: retain direct, center and inherited counts for each corpus and placement
#   owner: The-Interdependency/uchc
#   public_surface: HeatMaps
#   internal_surface: _counts, _frames
#   auth_boundary: none
#   storage_boundary: read
#   network_boundary: none
#   user_data_boundary: none
#   admin_only: false
#   tests: reconcile group totals, repeated spellings, glyphs and center aliases
#   rollout: simultaneous English attention
#   rollback: select an isolated comparison control
# === END MODULE_BUILD ===
# === CONTRACTS ===
# id: english_frame_multiplicity
#   given: recursive_heat tables and requested native frames
#   then: preserve all six integer channels and count each centered trigger once
# === END CONTRACTS ===
import csv
from collections import defaultdict
from fractions import Fraction
from pathlib import Path

from .lexical_grid import TURNS, bearing, grid, spelling, surfaces
from .recursive_heat import runs

_CHANNELS = tuple(f'{corpus}_{mode}' for corpus in ('ewt', 'gum')
                  for mode in ('direct', 'center', 'inherited'))
_ZERO = (0,) * len(_CHANNELS)
_CENTERS = {'centered definition star', 'centered affix star', 'character star', 'example star'}


def _counts(row, names):
    values = tuple(int(row[name]) for name in names)
    if min(values) < 0:
        raise ValueError('negative heat')
    return values


def _frames(folder):
    """Stream the full projection and reconcile every role against arity.csv."""
    groups = defaultdict(lambda: [0] * 8)
    with (folder / 'frames.csv').open(encoding='utf8', newline='') as stream:
        for index, row in enumerate(csv.DictReader(stream), 1):
            if int(row['id']) != index:
                raise ValueError('noncontiguous frame IDs')
            values = _counts(row, _CHANNELS)
            role, arity = row['role'], int(row['arity'])
            totals = groups[role, arity]
            totals[0] += 1
            totals[1] += int(any(values))
            for i, x in enumerate(values, 2):
                totals[i] += x
            yield role, row['surface'], values
    with (folder / 'arity.csv').open(encoding='utf8', newline='') as stream:
        for row in csv.DictReader(stream):
            actual = groups.pop((row['role'], int(row['arity'])), None)
            if actual != list(_counts(row, ('frames', 'active', *_CHANNELS))):
                raise ValueError('frame totals differ from arity table')
    if groups:
        raise ValueError('missing arity rows')


class HeatMaps:
    """Bind a requested subdomain of the maps to exact geometry.

    Channels are direct, center and inherited in EWT, then in written GUM.
    Pass only intact sibling definitions in sequences. Fresh proposals obtain
    their own direct span counts from records, never a masked row's heat.
    """

    def __init__(self, folder, units, sequences, centers):
        folder = Path(folder)
        # Surface strings narrow disk reads. Only reconstructed frame keys
        # can supply an observation to a placement.
        units, sequences, centers = set(units), set(sequences), set(centers)
        words = {surfaces(f) for f in units | centers}
        spans = {surfaces(f) for f in sequences}
        unit_heat = defaultdict(lambda: list(_ZERO))
        span_heat = {}
        self._glyphs, self._centers = {}, {}
        # A missing corpus row must not silently turn its spans cold.
        balance = defaultdict(lambda: [0, 0])
        records = set()
        with (folder / 'records.csv').open(encoding='utf8', newline='') as stream:
            for row in csv.DictReader(stream):
                text = row['surface']
                a, b = _counts(row, ('ewt', 'gum'))
                parts = runs(text)
                if text in records or not a+b or len(parts) != int(row['arity']):
                    raise ValueError('duplicate or invalid corpus record')
                records.add(text)
                for unit in parts:
                    balance[unit][0] += a
                    balance[unit][1] += b
        glyph_counts = defaultdict(lambda: [0, 0])
        with (folder / 'runs.csv').open(encoding='utf8', newline='') as stream:
            for row in csv.DictReader(stream):
                text = row['unit']
                direct = _counts(row, ('ewt', 'gum'))
                if balance.pop(text, None) != list(direct):
                    raise ValueError('duplicate, unobserved or invalid run')
                for char in text:
                    glyph_counts[char][0] += direct[0]
                    glyph_counts[char][1] += direct[1]
                if text in words and (key := spelling(text)) in units:
                    unit_heat[key][0], unit_heat[key][3] = direct

        if balance:
            raise ValueError('corpus records differ from run map')
        inventory_heat = {}
        for role, text, heat in _frames(folder):
            if role == 'glyph':
                if text not in TURNS or text in inventory_heat:
                    raise ValueError('duplicate glyph or inconsistent run map')
                inventory_heat[text] = heat
            elif role == 'definition' and text in spans:
                frame = grid.sequence(map(spelling, runs(text)))
                if frame in sequences:
                    # Distinct definition IDs may share one geometry. The
                    # observed span is the same, inherited incidences add.
                    if frame in span_heat:
                        prior = span_heat[frame]
                        if prior[::3] != heat[::3]:
                            raise ValueError('conflicting direct span counts')
                        heat = tuple(x if i % 3 == 0 else x + prior[i]
                                     for i, x in enumerate(heat))
                    span_heat[frame] = heat
            elif text in words and (role == 'spelling' or role in _CENTERS):
                key = spelling(text)
                if key in centers and role == 'centered definition star':
                    if key in self._centers:
                        raise ValueError('duplicate centered definition star')
                    self._centers[key] = (0, heat[1], 0, 0, heat[4], 0)
                if key in units:
                    # Spelling aliases share a single run observation.
                    # Local star rows mirror the centered rows and are skipped.
                    counts = unit_heat[key]
                    for i in (2, 5) if role == 'spelling' else (1, 4):
                        counts[i] += heat[i]
        # Required for current heat: the older frame-only maps omitted every
        # inherited primitive incidence. Include scalar fallback bearings too.
        with (folder / 'glyphs.csv').open(encoding='utf8', newline='') as stream:
            for row in csv.DictReader(stream):
                text = row['scalar']
                turn = Fraction(int(row['turn_numerator']), int(row['turn_denominator']))
                heat = _counts(row, _CHANNELS)
                if (bearing(text) != turn or turn in self._glyphs
                        or glyph_counts.pop(text, [0, 0]) != list(heat[::3])
                        or heat[1] or heat[4]):
                    raise ValueError('invalid primitive heat or inconsistent run map')
                if text in inventory_heat and inventory_heat.pop(text) != heat:
                    raise ValueError('primitive heat differs from inventory frame')
                self._glyphs[turn] = heat
        def primitive_turns(parts):
            for part in parts:
                if isinstance(part, Fraction):
                    yield part
                else:
                    yield from primitive_turns(part)
        required = set(TURNS.values())
        for frame in units | sequences | centers:
            required.update(primitive_turns(grid.read(frame)[1]))
        if glyph_counts or inventory_heat or not required <= self._glyphs.keys():
            raise ValueError('incomplete glyph map')
        if set(span_heat) != sequences:
            raise ValueError('missing requested definition heat')
        if set(self._centers) != centers:
            raise ValueError('missing requested centered definition heat')
        self._units = {key: tuple(v) for key, v in unit_heat.items()}
        self._sequences = span_heat

    def drop_sequences(self):
        """Discard the definition index after binding intact siblings."""
        del self._sequences

    def glyph(self, turn):
        """Pass a glyph's local bearing, before cumulative rotation."""
        return self._glyphs.get(turn, _ZERO)

    def unit(self, frame):
        return self._units.get(frame, _ZERO)

    def sequence(self, frame):
        return self._sequences.get(frame, _ZERO)

    def center(self, frame):
        return self._centers.get(frame, _ZERO)
