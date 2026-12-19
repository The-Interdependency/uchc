"""Simultaneous English blank experiment. See README for reproduction."""
# === MODULE_BUILD ===
# id: english_joint_inference
#   module_name: joint_inference
#   module_kind: experiment
#   summary: Apply simultaneous recursive and enclosing attention to true gaps.
#   owner: UCHC
#   public_surface: experiment, evaluate
#   internal_surface: _jobs, _copies, _arrays, _load
#   tests: paired and rotated blanks, multiplicity and surround controls
#   rollout: both attention flags together
#   rollback: select a single diagnostic flag
#   auth_boundary: none
#   storage_boundary: write
#   network_boundary: none
#   user_data_boundary: none
#   admin_only: false
# === END MODULE_BUILD ===
# === CONTRACTS ===
# id: simultaneous_english_blanks
#   given: intact frames outside a gap, proposed interiors and six-channel heat
#   then: expose every surviving native path and leave competing completions unresolved
# === END CONTRACTS ===
import csv
import json
import sqlite3
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from multiprocessing import get_context

from ucns.joint_attention import Surround
from .heat_inference import PAIRS, _span_index, _locate, _near, _outcome
from .heat_maps import HeatMaps
from .lexical_grid import surfaces

LANES = ('cold', 'presence', 'ewt', 'gum', 'direct', 'center', 'inherited', 'full')
MODES = (*LANES, 'without_center', 'without_siblings', 'local_only', 'without_local',
         'without_inner')


def _copies(values):
    a, b, c, d, e, f = values
    return (0, int(any(values)), a+b+c, d+e+f, a+d, b+e, c+f, sum(values))


def _span(pair):
    a, b = pair
    return _copies((a, 0, 0, b, 0, 0))


def _local_heat(frame, maps):
    """Carry the six attached counts; materialize a projection only at its consumer."""
    prior = 0
    for p in frame:
        yield maps.unit(p.interior) if p.interior else maps.glyph((p.turn - prior) % 1)
        prior = p.turn


def _arrays(frame, maps):
    # Historical joint lanes retain their exact interpretation.
    for counts in _local_heat(frame, maps):
        yield _copies(counts)


def evaluate(job, maps):
    """The decision boundary. No answer, old joint, fit, label or slot ID."""
    center, siblings, pool, left, right, before, after, exposures, spans = job
    sides = tuple(side[0] for side in (before, after[::-1]) if side)
    if not sides:
        # A single-run definition has no intact local comparison operand.
        return [None] * len(pool)
    focus = Surround(center, siblings, _copies(maps.center(center)),
                     [_copies(v) for v in exposures])
    side_arrays = tuple(tuple(_arrays(s, maps)) for s in sides)
    def parts(seq):
        return tuple(_copies(maps.unit(x)) for x in seq)
    lc, rc, bc, ac = map(parts, (left, right, before, after))
    rows = []
    for x, (near, definition) in zip(pool, spans, strict=True):
        heat = _copies(maps.unit(x))
        local = (tuple(_arrays(x, maps)), *side_arrays)
        window = ((*before, x, *after), len(before), (*bc, heat, *ac), _span(near))
        whole = ((*left, x, *right), len(left), (*lc, heat, *rc), _span(definition))
        trace = focus.trace(x, sides, local, window, whole)
        paths = trace.paths()
        outer = trace.window[-1] & trace.whole[-1] & trace.surround[-1]
        rows.append((*paths, trace.paths(trace.without_center)[-1],
                     trace.paths(trace.without_siblings)[-1], trace.local[-1],
                     outer, trace.overlay[-1] & outer))
    return rows


def _load(uri, *, require_v3=False):
    # The only access to the intact question. Never compute measured fits.
    db = sqlite3.connect(uri, uri=True)
    try:
        if require_v3 and db.execute("PRAGMA user_version").fetchone()[0] != 3:
            raise ValueError("native v3 geometry required")
        return {w: _locate(db, w) for pair in PAIRS for w in pair.split()}
    finally:
        db.close()


def _jobs(data):
    words = [pair.split() for pair in PAIRS]
    for shift in (0, 1):
        for index, (target, _) in enumerate(words):
            context = words[(index + shift) % len(words)][1]
            center, branches = data[target]
            pool = tuple(sorted({p.interior for b in data[context][1] for p in b.interior}))
            for j, branch in enumerate(branches):
                parts = tuple(p.interior for p in branch.interior)
                siblings = tuple(b.interior for k, b in enumerate(branches) if k != j)
                for i, part in enumerate(parts):
                    answer = surfaces(part)
                    if answer.isalpha():
                        l, r = parts[:i], parts[i+1:]
                        labels = dict(shift=shift, target=target, context=context,
                                      definition=j, slot=i, answer=answer)
                        yield labels, (center, siblings, pool, l, r, *_near(l, r))


def _init(maps):
    global _maps
    _maps = maps


def _worker(job):
    return evaluate(job, _maps)


def _proposals(jobs, lookup, maps):
    for _, job in jobs:
        _, _, pool, l, r, before, after = job
        spans = tuple((lookup((*before, x, *after)), lookup((*l, x, *r))) for x in pool)
        yield (*job, tuple(maps.sequence(s) for s in job[1]), spans)


def experiment(database, folder, workers=1):
    path = Path(folder)
    data = _load(Path(database).resolve().as_uri()+'?mode=ro')
    jobs = list(_jobs(data))
    units = {p.interior for _, branches in data.values() for b in branches for p in b.interior}
    sequences = {b.interior for _, branches in data.values() for b in branches}
    centers = {center for center, _ in data.values()}
    maps = HeatMaps(path, units, sequences, centers)
    # Only geometry reaches the span matcher, including punctuation and SPACE.
    lookup = _span_index(path, ((j[2], j[3], j[4]) for _, j in jobs))
    print('joint gaps', len(jobs), flush=True)
    proposals = list(_proposals(jobs, lookup, maps))
    maps.drop_sequences()
    del lookup
    counts = Counter()
    # Spawn clean workers. The projection handed to them has no definition
    # index, and each job contains only its intact sibling multiplicities.
    with ProcessPoolExecutor(workers, initializer=_init, initargs=(maps,),
                             mp_context=get_context("spawn")) as pool, (
            path/'joint-trials.jsonl').open('w', encoding='utf8') as out:
        results = pool.map(_worker, proposals)
        for index, ((label, job), raw, traces) in enumerate(zip(jobs, proposals, results, strict=True)):
            options = job[2]
            admitted = {}
            for k, mode in enumerate(MODES):
                active = [x for x, row in zip(options, traces, strict=True) if row and row[k]]
                outcome = _outcome(active, label['answer'])
                counts[label['shift'], mode, outcome] += 1
                admitted[mode] = outcome
            record = dict(**label, results=admitted, no_neighbor=not (job[5] or job[6]),
                          candidates={surfaces(x): [maps.unit(x), spans, trace]
                                      for x, spans, trace in zip(options, raw[-1], traces, strict=True)})
            out.write(json.dumps(record, ensure_ascii=False, separators=(',', ':'))+'\n')
            if (index+1) % 100 == 0:
                print('completed', index+1, flush=True)
    with (path/'joint-inference.csv').open('w', newline='', encoding='utf8') as stream:
        writer = csv.writer(stream)
        fields = ('correct', 'wrong', 'ambiguous', 'absent')
        writer.writerow(('shift', 'mode', *fields))
        for shift in (0, 1):
            for m in MODES:
                writer.writerow((shift, m, *(counts[shift,m,k] for k in fields)))
