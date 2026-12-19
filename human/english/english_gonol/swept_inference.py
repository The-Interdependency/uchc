"""English blank experiment using native orbit sections at every scale."""
# === MODULE_BUILD ===
# id: english_swept_inference
#   module_name: swept_inference
#   module_kind: experiment
#   summary: Bind the English joint pools and full heat to UCNS native orbits.
#   owner: UCHC
#   public_surface: experiment, evaluate
#   internal_surface: _init, _worker, _frames
#   tests: hmmm
#   rollout: explicit module invocation
#   rollback: use joint_inference
#   auth_boundary: none
#   storage_boundary: heat directory and separate sweep outputs
#   network_boundary: none
#   user_data_boundary: none
#   admin_only: false
# === END MODULE_BUILD ===
# === CONTRACTS ===
# id: english_swept_paths
# given: stored native v3 English frames, matching heat archive and the two existing context pools
# then: replay stored geometry, reject divergent heat projections, preserve all six exposure coordinates alongside the aggregate, and report every candidate width before checking answers
# === END CONTRACTS ===
import csv
import json
from collections import Counter
from contextlib import nullcontext
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path

from ucns.native_sweep import Sweep, SpaceSweep, NestedSweep
from ucns.normal_grid import sequence, star

from .heat_inference import PAIRS, _outcome, _span_index
from .heat_maps import HeatMaps, _CHANNELS
from .joint_inference import _local_heat, _jobs, _load, _proposals
from .lexical_grid import spelling, surfaces
from .recursive_heat import runs

MODES = ('full', 'cold', 'unswept')


def _projected_frames(path):
    """Independently reconstruct the selected heat projection for comparison only."""
    names = {word for pair in PAIRS for word in pair.split()}
    definitions, targets = {}, {}
    with (path/'frames.csv').open(encoding='utf8', newline='') as stream:
        for row in csv.DictReader(stream):
            if row['role'] == 'definition':
                definitions[int(row['id'])] = row['surface']
            if row['role'] == 'centered definition star' and row['surface'] in names:
                if row['surface'] in targets:
                    raise ValueError('duplicate target star')
                targets[row['surface']] = tuple(map(int, row['children'].split()[1:]))
    if targets.keys() != names:
        raise ValueError('missing target star')
    return {k: (spelling(k), star(sequence(map(spelling, runs(definitions[i])))
                                 for i in ids)) for k, ids in targets.items()}


def _frames(database, path):
    """Native geometry is authoritative; heat CSV is an observation."""
    uri = Path(database).resolve().as_uri() + '?mode=ro'
    actual = _load(uri, require_v3=True)
    projected = _projected_frames(path)
    if actual != projected:
        raise ValueError('heat projection differs from stored native geometry')
    return actual


class CoupledSweep(NestedSweep):
    """Freeze only the extra attention joints for a paired replay."""

    def __init__(self, center, siblings, counts):
        super().__init__(center, siblings, counts, coupled=True)


def _evaluate(job, maps, sweep_type, project, sweep_kwargs):
    """Project only the explicitly selected heat coordinate into native geometry."""
    center, siblings, pool, left, right, before, after, exposures, spans = job
    sides = tuple(side[0] for side in (before, after[::-1]) if side)
    if not sides:
        return [None] * len(pool)
    # _near retains intervening whitespace. Its outer endpoints are
    # the comparison operands, even if they are not adjacent to the gap.
    positions = tuple(i for i, side in ((0, before), (len(before)+len(after), after)) if side)
    origin = center, project(maps.center(center))
    satellites = tuple((s, project(e)) for s, e in zip(siblings, exposures, strict=True))

    def glyphs(frame):
        return tuple(project(v) for v in _local_heat(frame, maps))

    def copies(parts):
        return tuple(project(maps.unit(p)) for p in parts)

    def span(pair):
        a, b = pair
        return project((a, 0, 0, b, 0, 0))

    lc, rc, bc, ac = map(copies, (left, right, before, after))
    adjacent = tuple(map(glyphs, sides))
    if issubclass(sweep_type, NestedSweep):
        sweep = sweep_type(origin, satellites, glyphs, **sweep_kwargs)
    else:
        sweep = sweep_type(origin, satellites, **sweep_kwargs)
    result = []
    for x, (near, full) in zip(pool, spans, strict=True):
        heat = project(maps.unit(x))
        window = ((*before, x, *after), len(before), (*bc, heat, *ac), span(near))
        whole = ((*left, x, *right), len(left), (*lc, heat, *rc), span(full))
        result.append(sweep.paths(x, sides, (glyphs(x), *adjacent), window, whole,
                                  positions=positions))
    return result


def evaluate(job, maps, sweep_type=Sweep, **sweep_kwargs):
    """Carry the original aggregate path unchanged."""
    return _evaluate(job, maps, sweep_type, sum, sweep_kwargs)


def evaluate_vector(job, maps, sweep_type, **sweep_kwargs):
    """Challenge the aggregate with all six native exposure coordinates.

    Every coordinate uses identical occurrence-slot rotations and carriers.
    Native interference takes place inside each coordinate, before support.
    No cross-coordinate voting, ranking, or invented phase law is applied.
    """
    from operator import itemgetter

    lanes = [_evaluate(job, maps, sweep_type, itemgetter(i), sweep_kwargs)
             for i in range(len(_CHANNELS))]
    result = []
    for rows in zip(*lanes, strict=True):
        if any(row is None for row in rows):
            if not all(row is None for row in rows):
                raise ValueError('heat coordinate changed geometry eligibility')
            result.append(None)
        else:
            result.append(rows)
    return result


def _init(maps, sweep_type, sweep_kwargs, vector=False):
    global _maps, _sweep_type, _sweep_kwargs, _vector
    _sweep_kwargs = sweep_kwargs
    _sweep_type = sweep_type
    _maps = maps
    _vector = vector


def _worker(job):
    values = evaluate(job, _maps, _sweep_type, **_sweep_kwargs)
    if not _vector:
        return values, None, None
    vector = evaluate_vector(job, _maps, _sweep_type, **_sweep_kwargs)
    # Carry: the SPACE transported support is a prior functioning native
    # operation. Retain its interval result on the SAME masked operands.
    # Do not replace it with the signed sampled field or combine their widths
    # into an externally invented semantic score.
    space = evaluate(job, _maps, SpaceSweep)
    return values, vector, space


def experiment(database, folder, workers=1, *, space=False, harmonics=False,
               perspective=False, nested=False, coupled=False, coherent=False, axial=False,
               layout_seed=None, samples=128, aggregate_only=False):
    """Historical compatibility API; current CLI uses complete_run.experiment.

    Explicit historical modes and all prior outputs retain their semantics.
    """
    selected = (space, harmonics, perspective, nested, coupled, coherent, axial)
    if sum(selected) > 1:
        raise ValueError('choose one experiment')
    # Preserve the historical API default for exact replay. The CLI dispatch
    # below selects the current complete-native driver when no control is named.
    coherent = coherent or not any(selected)
    if not coherent and (layout_seed is not None or samples != 128):
        raise ValueError('layout seed and sample count are coherent controls')
    vector = coherent and not aggregate_only
    kwargs = {}
    modes = ('full', 'cold', 'untransported') if space else MODES
    prefix = 'space' if space else 'swept'
    sweep_type = SpaceSweep if space else Sweep
    if nested or coupled:
        if perspective or space or harmonics or (nested and coupled):
            raise ValueError('choose one experiment')
        sweep_type = CoupledSweep if coupled else NestedSweep
        modes = ('candidate', 'definition', 'locked', 'cold', 'coarse')
        prefix = 'coupled' if coupled else 'nested'
    if perspective:
        if space or harmonics:
            raise ValueError('choose one experiment')
        from ucns.native_sweep import PerspectiveSweep
        sweep_type = PerspectiveSweep
        modes = ('candidate', 'definition', 'locked', 'cold', 'coarse')
        prefix = 'perspective'
    if harmonics:
        if space:
            raise ValueError('choose one experiment')
        from ucns.native_sweep import HarmonicSweep
        sweep_type = HarmonicSweep
        modes = ('full', 'reciprocal', 'angular', 'scale', 'cold')
        prefix = 'harmonic'
    if coherent:
        from .triple_spin import CoherentTriple, MODES as coherent_modes
        sweep_type, modes = CoherentTriple, coherent_modes
        prefix = 'coherent' if layout_seed is None else f'coherent-control-{layout_seed}'
        kwargs = dict(layout_seed=layout_seed, samples=samples)
    path = Path(folder)
    data = _frames(database, path)
    jobs = list(_jobs(data))
    branches = {b.interior for _, bs in data.values() for b in bs}
    maps = HeatMaps(path, {p.interior for b in branches for p in b},
                    branches, {c for c, _ in data.values()})
    lookup = _span_index(path, ((j[2], j[3], j[4]) for _, j in jobs))
    proposals = list(_proposals(jobs, lookup, maps))
    maps.drop_sequences()
    del lookup
    counts = Counter()
    with ProcessPoolExecutor(workers, mp_context=get_context('spawn'),
                             initializer=_init, initargs=(maps, sweep_type, kwargs, vector)) as pool, (
            path/f'{prefix}-trials.jsonl').open('w', encoding='utf8') as out, (
            (path/f'{prefix}-vectors.jsonl').open('w', encoding='utf8')
            if vector else nullcontext()) as vector_out:
        for index, ((label, job), (values, coordinates, space)) in enumerate(zip(
                jobs, pool.map(_worker, proposals), strict=True), 1):
            pairs = list(zip(job[2], values, strict=True))
            results = {}
            for i, mode in enumerate(modes):
                options = [x for x, v in pairs if v and v[i] > 0]
                results[mode] = _outcome(options, label['answer'])
                counts[label['shift'], mode, results[mode]] += 1
            candidates = {surfaces(x): list(map(str, v)) if v else None for x, v in pairs}
            print(json.dumps(dict(**label, results=results, candidates=candidates),
                             ensure_ascii=False), file=out)
            if vector_out is not None:
                # Preserve the full channel-by-mode tensor; neither labels nor
                # scalar outcomes participate in its construction.
                options = {}
                for candidate, row in zip(job[2], coordinates, strict=True):
                    options[surfaces(candidate)] = (None if row is None else
                        [list(map(str, values)) for values in row])
                intervals = {surfaces(x): (list(map(str, v)) if v is not None else None)
                             for x, v in zip(job[2], space, strict=True)}
                print(json.dumps(dict(**label, channels=_CHANNELS, modes=modes,
                                      candidates=options,
                                      space_layout='canonical-frequency-even',
                                      space_modes=('full', 'cold', 'untransported'),
                                      space_candidates=intervals),
                                 ensure_ascii=False), file=vector_out)
            if index % 100 == 0:
                print('completed', index, flush=True)
    with (path/f'{prefix}-inference.csv').open('w', newline='') as out:
        writer = csv.writer(out)
        fields = ('correct', 'wrong', 'ambiguous', 'absent')
        writer.writerow(('shift', 'mode', *fields))
        for shift in (0, 1):
            for mode in modes:
                writer.writerow((shift, mode, *(counts[shift, mode, f] for f in fields)))


def main(argv=None):
    import argparse
    from .complete_run import add_arguments, dispatch
    parser = argparse.ArgumentParser(description='Current six native temperature fields plus separate source-whole support; explicit flags retain historical controls.')
    parser.add_argument('database', type=Path, help='native v3 lexical grid database')
    parser.add_argument('folder', type=Path)
    parser.add_argument('--workers', type=int, default=1)
    parser.add_argument("--space", action="store_true")
    parser.add_argument("--harmonics", action="store_true")
    parser.add_argument("--perspective", action="store_true")
    parser.add_argument("--nested", action="store_true")
    parser.add_argument("--coupled", action="store_true")
    parser.add_argument("--coherent", action="store_true")
    parser.add_argument("--axial", action="store_true", help="historical all-axis control")
    parser.add_argument("--layout-seed", type=int)
    parser.add_argument("--samples", type=int, default=128, help="legacy diagnostic draws; the current primary field is static")
    parser.add_argument("--aggregate-only", action="store_true",
                        help="historical coherent-only replay (use a separate output directory)")
    parser.add_argument('--historical', action='store_true', help='replay the historical coherent default and output layout')
    add_arguments(parser)
    args = parser.parse_args(argv)
    historical = args.historical or any((args.space,args.harmonics,args.perspective,args.nested,
                                         args.coupled,args.coherent,args.axial))
    if not historical:
        if args.layout_seed is not None or args.aggregate_only:
            parser.error('layout-seed and aggregate-only require an explicit --coherent or --historical profile')
        return dispatch(args)
    if (args.output is not None or args.scope!='owners' or args.job_limit is not None or args.job_index is not None or
            args.rule!='available' or args.policy!='all' or args.heat!='all' or args.run or
            args.ewt is not None or args.gum is not None or args.records_per_corpus is not None or
            args.memory_budget_mib_per_worker!=3072 or args.memory_reserve_mib!=1024 or
            args.output_budget_mib!=2048 or args.disk_reserve_mib!=1024):
        parser.error('scope, policy, temperature, output and resource controls belong to the complete-native profile')
    return experiment(args.database, args.folder, args.workers, space=args.space, harmonics=args.harmonics,
               perspective=args.perspective, nested=args.nested, coupled=args.coupled,
               coherent=args.coherent, axial=args.axial, layout_seed=args.layout_seed, samples=args.samples,
               aggregate_only=args.aggregate_only)


if __name__ == "__main__":
    main()
