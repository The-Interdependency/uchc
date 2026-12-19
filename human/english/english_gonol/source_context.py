"""Native corpus-whole to lexical-whole comparisons at shared occurrences.

The geometry producer owns the joined field and its candidate support rule.
Source addresses identify observations; they never enter that calculation.
This path retains individual contexts rather than six aggregated counts.
"""
# === MODULE_BUILD ===
# id: english_source_context
# module_name: source_context
# module_kind: experiment
# owner: UCHC
# public_surface: SourceRecord, SourceOccurrence, ContextEvidence, records, targets, index, comparisons, evaluate, select
# === END MODULE_BUILD ===
# === CONTRACTS ===
# id: native_source_context
# given: exact source records, masked native proposals and shared closed occurrences
# then: retain both complete native wholes, their actual occurrence paths and every geometric support outcome without source-name weights or ranking
# === END CONTRACTS ===
from dataclasses import dataclass
from pathlib import Path

from ucns.normal_grid import centered, read, separate, sequence, star
from ucns.affine_join import shared_occurrence, shared_support

from .lexical_grid import spelling
from .recursive_heat import runs


@dataclass(frozen=True, slots=True)
class SourceRecord:
    file: str
    line: int
    ordinal: int
    geometry: tuple


@dataclass(frozen=True, slots=True)
class SourceOccurrence:
    record: SourceRecord
    path: tuple


@dataclass(frozen=True, slots=True)
class ContextEvidence:
    source: SourceOccurrence
    lexical_path: tuple
    observer_path: tuple
    joined: object
    field: object


def records(folder, *, written=False):
    """Construct every admitted source record in its original file order.

    Admission matches recursive_heat.records: all EWT and written GUM.
    Identical texts remain distinct occurrences. The native construction
    retains punctuation, whitespace, exact scalars and ordered interiors.
    """
    ordinal = 0
    name = 'gum' if written else 'ewt'
    for split in ('train', 'dev', 'test'):
        path = Path(folder) / f'en_{name}-ud-{split}.conllu'
        include = not written
        with path.open(encoding='utf8') as stream:
            for line_number, line in enumerate(stream, 1):
                if written and line.startswith('# newdoc'):
                    include = False
                if written and line.startswith('# meta::modality = '):
                    include = line.rstrip() == '# meta::modality = written'
                if include and line.startswith('# text = '):
                    text = line[9:].removesuffix('\n')
                    geometry = sequence(map(spelling, runs(text)))
                    yield SourceRecord(path.name, line_number, ordinal, geometry)
                    ordinal += 1


def _closed(frame, path=()):
    """Enumerate native closed occurrences without merging equal siblings."""
    if any(not s.radius for s in frame):
        separate(frame)
    else:
        read(frame)
    yield path, frame
    for i, spoke in enumerate(sorted(frame, key=lambda s: (s.radius, s))):
        if spoke.interior:
            yield from _closed(spoke.interior, (*path, i))


def index(source_records, targets):
    """Retain every matching whole and path; native equality admits a match.

    Targets narrow the materialized domain, not the geometry of an admitted
    source whole. Dictionary keys are native frames, never source labels.
    """
    found = {frame: [] for frame in targets}
    for frame in found:
        if any(not s.radius for s in frame):
            separate(frame)
        else:
            read(frame)
    for record in source_records:
        if type(record) is not SourceRecord:
            raise TypeError('expected a source record')
        for path, frame in _closed(record.geometry):
            if frame in found:
                found[frame].append(SourceOccurrence(record, path))
    return {frame: tuple(items) for frame, items in found.items()}


def _wholes(job):
    center, siblings, pool, left, right, *_ = job
    for candidate in pool:
        definition = sequence((*left, candidate, *right))
        whole = centered(center, star((*siblings, definition)))
        # The active definition was appended after every sibling. Both native
        # sorts are stable, so the final equal slot is that actual occurrence;
        # identical siblings remain separate in their own native normal slots.
        active = max(i for i, spoke in
                     enumerate(sorted(whole, key=lambda s: (s.radius, s)))
                     if spoke.radius and spoke.interior == definition)
        placements = ((active, len(left)),)
        yield candidate, whole, placements


def targets(job):
    """Closed participants required by every complete proposed lexical whole."""
    return frozenset(frame for _, whole, _ in _wholes(job)
                     for _, frame in _closed(whole))


def comparisons(job, contexts):
    """Compare each proposed occurrence with every retained native context.

    The whole contains the center, every sibling and the active definition.
    Equal definitions retain their distinct native placements. The actual
    active occurrence is carried through the constructor's stable ordering.
    Missing local comparison operands retain the historical absence boundary.
    """
    _, _, _, _, _, before, after, *_ = job
    if not before and not after:
        return
    if not targets(job) <= contexts.keys():
        raise ValueError('incomplete native source context index')
    for candidate_index, (_, whole, placements) in enumerate(_wholes(job)):
        for path, participant in _closed(whole):
            for occurrence in contexts.get(participant, ()):
                if type(occurrence) is not SourceOccurrence:
                    raise TypeError('expected a source occurrence')
                joined = shared_occurrence(occurrence.record.geometry, occurrence.path,
                                           whole, path)
                for observer in placements:
                    yield candidate_index, ContextEvidence(occurrence, path, observer, joined,
                        shared_support(joined, observer_path=observer))


def evaluate(job, contexts):
    """Retain all field arrays; use comparisons to stream larger scopes."""
    if not job[5] and not job[6]:
        return tuple(None for _ in job[2])
    rows = [[] for _ in job[2]]
    for candidate, evidence in comparisons(job, contexts):
        rows[candidate].append(evidence)
    return tuple(tuple(items) for items in rows)


def select(job, contexts):
    """Retain every candidate with any positive native joined support.

    This frozen candidate rule does not rank counts or use answer labels.
    Missing source exposure supplies no positive support. Multiple accepted
    candidates remain unresolved; individual source outcomes stay available
    through evaluate.
    """
    supported = set()
    for candidate, evidence in comparisons(job, contexts):
        if evidence.field.supported:
            supported.add(candidate)
    return tuple(frame for i, frame in enumerate(job[2]) if i in supported)
