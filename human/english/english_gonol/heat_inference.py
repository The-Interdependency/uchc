"""Replay observed joints and true gaps using exact corpus multiplicities."""
# === MODULE_BUILD ===
# id: english_heat_inference
# module_kind: inference
# public_surface: experiment
# === END MODULE_BUILD ===
# === CONTRACTS ===
# id: native_heat_admission
# given: full centered geometry and independent corpus counts
# then: report every active placement, leaving ties unresolved
# === END CONTRACTS ===
import csv
import json
import sqlite3
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from .lexical_grid import spelling, surfaces, restore, completions, grid
from .recursive_heat import runs

PAIRS = ('halve half|thermometer temperature|ice water|bank money|dog animal|'
         'tree plant|river stream|walk run|book read|sun light').split('|')


def _locate(db, text):
    key, = db.execute("""SELECT c.root FROM words w JOIN stars s ON w.root=s.owner
                         JOIN centered c ON c.local=s.root WHERE w.surface=?""", (text,)).fetchone()
    center, star = grid.separate(restore(db, key))
    if center != spelling(text):
        raise ValueError('prompt geometry differs')
    return center, star


def _trial(job):
    uri, target, context = job
    db = sqlite3.connect(uri, uri=True)
    try:
        center, star = _locate(db, target)
        _, source = _locate(db, context)
    finally:
        db.close()
    choices = sorted({p.interior for s in source for p in s.interior})
    pool = tuple(choices)
    cases = []
    for j, branch in enumerate(star):
        seq = branch.interior
        for i, p in enumerate(seq):
            answer = surfaces(p.interior)
            if not answer.isalpha():
                continue
            masked = seq[:i] + (p._replace(interior=()),) + seq[i+1:]
            fits = []
            for trial in completions(masked, i, choices):
                rebuilt = grid.sequence(x.interior for x in trial)
                satellites = grid.star(rebuilt if n == j else s.interior for n,s in enumerate(star))
                if rebuilt != trial or grid.separate(grid.centered(center, satellites)) != (center, satellites):
                    raise ValueError('inconsistent attachment')
                fits.append(trial[i].interior)
            # Only intact child interiors survive the blank. No cumulative headings,
            # heights, vectors or owning star measurements pass to the heat lookup.
            left = tuple(x.interior for x in seq[:i])
            right = tuple(x.interior for x in seq[i+1:])
            cases.append((j, i, answer, fits, left, right))
    return pool, cases


def _near(left, right):
    # Retain all intervening whitespace and one nonspace run on each available side.
    i, j = len(left), 0
    while i and surfaces(left[i-1]).isspace():
        i -= 1
    while j < len(right) and surfaces(right[j]).isspace():
        j += 1
    return left[max(0,i-1):], right[:j+1]


def _heats(folder, cases):
    return _span_index(folder, ((pool, left, right) for pool, trials in cases
                                for _, _, _, _, left, right in trials))


def _span_index(folder, queries):
    # Counters of complete ordered run interiors. The enclosing sequence is
    # deterministic for each tuple. Index only queried windows to bound memory.
    wanted = {}
    active = {}
    for pool, left, right in queries:
        for l, r in (_near(left, right), (left, right)):
            for x in pool:
                node = wanted
                for unit in (*l, x, *r):
                    node = node.setdefault(unit, {})
                node.setdefault(None, [0,0])
    with (folder/'records.csv').open(encoding='utf8', newline='') as stream:
        for row in csv.DictReader(stream):
            parts = tuple(spelling(u) for u in runs(row['surface']))
            for start in range(len(parts)):
                node = wanted
                for end in range(start, len(parts)):
                    node = node.get(parts[end])
                    if node is None:
                        break
                    if None in node:
                        if not any(node[None]):
                            frame = grid.sequence(parts[start:end+1])
                            active[frame] = node[None]
                        node[None][0] += int(row['ewt'])
                        node[None][1] += int(row['gum'])
    def lookup(units):
        node = wanted
        for unit in units:
            node = node[unit]
        # The trie only accelerates empty spans. Nonzero mass is read at
        # the actual complete recursive joint constructed from the proposal.
        return active[grid.sequence(units)] if any(node[None]) else (0,0)
    return lookup


def _outcome(options, answer):
    if not options:
        return 'absent'
    if len(options) > 1:
        return 'ambiguous'
    return 'correct' if spelling(answer) in options else 'wrong'


def _attend_job(job):
    from .geometric_attention import attend
    pool, left, right = job
    return [attend(x, left, right) for x in pool]


def _focused_jobs(uri, jobs, cases):
    db = sqlite3.connect(uri, uri=True)
    try:
        for (_, target, _), (pool, trials) in zip(jobs, cases, strict=True):
            center, branches = _locate(db, target)
            for j, _, _, _, left, right in trials:
                siblings = tuple(s.interior for k,s in enumerate(branches) if k != j)
                yield center, siblings, pool, left, right, *_near(left, right)
    finally:
        db.close()


def experiment(database, folder, workers=1, attention=False, inter_scale=False):
    if attention and inter_scale:
        from .joint_inference import experiment as joint
        return joint(database, folder, workers)
    if inter_scale:
        from .inter_scale import GATES, evaluate
    if attention:
        from .geometric_attention import GATES
    path = Path(folder)
    uri = Path(database).resolve().as_uri()+'?mode=ro'
    jobs = [(uri,p.split()[0],PAIRS[(i+s)%len(PAIRS)].split()[1])
            for s in (0,1) for i,p in enumerate(PAIRS)]
    with ProcessPoolExecutor(workers) as executor:
        cases = list(executor.map(_trial, jobs))
        if attention:
            work = ((pool, *_near(left,right)) for pool, trials in cases
                    for _,_,_,_,left,right in trials)
            decisions = iter(list(executor.map(_attend_job, work)))
        if inter_scale:
            responses = list(executor.map(evaluate, _focused_jobs(uri, jobs, cases)))
            decisions = iter(values for values, _ in responses)
            with (path/'landings.jsonl').open('w', encoding='utf8') as out:
                for _, counts in responses:
                    out.write(json.dumps(counts, sort_keys=True)+'\n')
    look = _heats(path, cases)
    observed = {}
    with (path/'runs.csv').open(encoding='utf8', newline='') as stream:
        for row in csv.DictReader(stream):
            observed[spelling(row['unit'])] = [int(row['ewt']),int(row['gum'])]
    inherited = {}
    candidates = {x for pool,_ in cases for x in pool}
    with (path/'frames.csv').open(encoding='utf8', newline='') as stream:
        for row in csv.DictReader(stream):
            if row['role'] == 'spelling' and spelling(row['surface']) in candidates:
                counts = inherited.setdefault(spelling(row['surface']), [0, 0])
                counts[0] += int(row['ewt_inherited'])
                counts[1] += int(row['gum_inherited'])
    totals = Counter()
    with (path/'trials.jsonl').open('w',encoding='utf8') as out:
        for index, ((_,target,context),(pool,trials)) in enumerate(zip(jobs,cases)):
            shift = index // len(PAIRS)
            for j,i,answer,fits,left,right in trials:
                l,r = _near(left,right)
                # Observed mass is a multiplicity. No weighting, winner-take-all
                # frequency rule, embedding distance or sense assignment.
                heat = {}
                for x in pool:
                    heat[x] = (observed.get(x,[0,0]),inherited.get(x,[0,0]),
                               look((*l,x,*r)),look((*left,x,*right)))
                admitted = dict(zip(pool,next(decisions),strict=True)) if attention or inter_scale else {}
                reports = {}
                for corpus, cols in [('ewt',(0,)),('gum',(1,)),('combined',(0,1))]:
                    modes = {'measured':fits, 'blank':pool}
                    for n,layer in enumerate(('run','inherited','near','definition')):
                        for mode,options in (('measured',fits),('blank',pool)):
                            modes[mode+'_'+layer] = [x for x in options if any(heat[x][n][k] for k in cols)]
                    if attention or inter_scale:
                        for name, options in list(modes.items()):
                            for gate in GATES:
                                modes[name+'_'+gate] = [x for x in options if gate in admitted[x]]
                    reports[corpus] = {m:_outcome(v,answer) for m,v in modes.items()}
                    for mode,result in reports[corpus].items():
                        totals[shift,corpus,mode,result] += 1
                out.write(json.dumps(dict(shift=shift,target=target,context=context,definition=j,
                          slot=i,answer=answer,fits=list(map(surfaces,fits)),heat={surfaces(x):v for x,v in heat.items()},results=reports,admitted={surfaces(x):v for x,v in admitted.items() if v}),ensure_ascii=False)+'\n')
    with (path/'inference.csv').open('w',newline='',encoding='utf8') as stream:
        writer = csv.writer(stream)
        labels = ['correct','wrong','ambiguous','absent']
        writer.writerow(['shift','corpus','mode',*labels])
        for group in sorted({k[:3] for k in totals}):
            writer.writerow([*group,*(totals[(*group,label)] for label in labels)])


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('database')
    parser.add_argument('folder')
    parser.add_argument('--workers',type=int,default=1)
    parser.add_argument('--attention',action='store_true')
    parser.add_argument('--inter-scale',action='store_true')
    experiment(**vars(parser.parse_args()))
