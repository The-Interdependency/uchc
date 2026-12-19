"""Replay a declared source-context geometry scope without a semantic ranker."""
import argparse
from collections import Counter
from hashlib import sha256
from itertools import chain, islice
import json
from pathlib import Path
import time

from ucns.normal_grid import sequence

from .joint_inference import _jobs, _load
from .lexical_grid import spelling, surfaces
from .source_context import comparisons, index, records, targets


def example():
    """Fixed controlled construction, with no expected or supplied answer."""
    before = tuple(map(spelling, ('sees', ' ')))
    after = tuple(map(spelling, (' ', 'animal')))
    sibling = sequence(map(spelling, ('the', ' ', 'animal')))
    return (spelling('context'), (sibling,), tuple(map(spelling, ('the', 'a'))),
            before, after, before, after)


def run(ewt, gum, output, *, records_per_corpus=8, database=None, jobs=1):
    """Stream the full chosen scope; counts and names never enter the field.

    Without a database, evaluate both fixed example proposals. With a native
    v3 database, evaluate every proposal in the first `jobs` eligible gaps of
    the existing benchmark. These are bounded scopes, not full-corpus claims.
    """
    if any(type(n) is not int or n <= 0 for n in (records_per_corpus, jobs)):
        raise ValueError('positive explicit record and job limits required')
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    if database is None:
        selected = [({'example': 'controlled-function-words'}, example())]
    else:
        native = _load(Path(database).resolve().as_uri()+'?mode=ro', require_v3=True)
        selected = list(islice(((label, job) for label, job in _jobs(native)
                               if job[5] or job[6]), jobs))
    source = tuple(chain(islice(records(ewt), records_per_corpus),
                         islice(records(gum, written=True), records_per_corpus)))
    needed = frozenset().union(*(targets(job) for _, job in selected))
    contexts = index(source, needed)
    inputs = {}
    for folder, corpus in ((ewt, 'ewt'), (gum, 'gum')):
        for split in ('train', 'dev', 'test'):
            path = Path(folder)/f'en_{corpus}-ud-{split}.conllu'
            inputs[f'{corpus}/{path.name}'] = sha256(path.read_bytes()).hexdigest()
    scope = dict(profile='native-source-context/1', records_per_corpus=records_per_corpus,
                 observed_records=len(source), requested_jobs=jobs, jobs=len(selected),
                 proposals=sum(len(job[2]) for _, job in selected), input_sha256=inputs,
                 database_sha256=None if database is None else sha256(Path(database).read_bytes()).hexdigest(),
                 support='any positive complete-vector shared-support margin',
                 full_corpus=False)
    (output/'scope.json').write_text(json.dumps(scope, indent=2)+'\n')
    counts = Counter()
    with (output/'fields.jsonl').open('w') as fields, (output/'trials.jsonl').open('w') as trials:
        for trial, (label, job) in enumerate(selected):
            accepted = set()
            for candidate, entry in comparisons(job, contexts):
                field = entry.field
                counts['joins'] += 1
                counts['supported_joins'] += field.supported
                if field.supported:
                    accepted.add(candidate)
                fields.write(json.dumps(dict(trial=trial, candidate=surfaces(job[2][candidate]),
                    source_file=entry.source.record.file, source_line=entry.source.record.line,
                    source_ordinal=entry.source.record.ordinal, source_path=entry.source.path,
                    lexical_path=entry.lexical_path, observer_path=entry.observer_path,
                    packets=len(field.addresses), dimensions=field.amplitudes.shape[1],
                    front_energy=field.front_energy, back_energy=field.back_energy,
                    margin=field.margin, supported=field.supported))+'\n')
                fields.flush()
            # Labels, including any benchmark answer, first appear after field construction.
            trials.write(json.dumps(dict(**label, trial=trial,
                accepted=[surfaces(job[2][i]) for i in sorted(accepted)],
                proposals=len(job[2])))+'\n')
            trials.flush()
    summary = dict(**scope, **counts, seconds=time.monotonic()-started)
    (output/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('ewt', type=Path)
    parser.add_argument('gum', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--records-per-corpus', type=int, default=8)
    parser.add_argument('--database', type=Path)
    parser.add_argument('--jobs', type=int, default=1)
    print(json.dumps(run(**vars(parser.parse_args())), indent=2))


if __name__ == '__main__':
    main()
