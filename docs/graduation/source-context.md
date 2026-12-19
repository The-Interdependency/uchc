# Native source-context comparison (candidate)

`english_gonol.source_context` replaces scalar heat input **for this new
experimental path** with individual source occurrence geometry. The historical
aggregate, six-coordinate, SPACE and Boolean paths remain independently usable.
This is a constructed comparison and candidate support law, not an assertion
that corpus exposure establishes a semantic answer.

The source reader admits the same EWT and written GUM text records as
`recursive_heat.records`, in original train/dev/test file order. Each admitted
record becomes a complete native sequence of exact run interiors. Whitespace,
punctuation, case and Unicode scalars are retained. Repeated equal records keep
their distinct source addresses and incidence multiplicity.

For every proposal, the lexical whole contains its embedded center, all intact
sibling definitions and the active proposed definition. The active occurrence
is tracked through the native constructor's stable sorting; an identical
sibling is not substituted for it. Every closed participant is eligible for
native equality matching to an actual source occurrence. The embedded center
and nested constituents therefore contribute through their actual attachment
paths, not through a named corpus or role axis.

UCNS `shared_occurrence` identifies the explicitly matched child while keeping
both whole constructions and their complete complementary native coordinates.
UCNS `shared_support` transports the candidate's actual origin and SPACE axis
into that joint chart. It carries every recursive packet, includes the shared
subtree once, and computes its declared signed forward/back complete-vector
energy. Source filenames, ordinals, role names, counts and reference answers
are absent from the producer call. Renaming provenance cannot change the field.

The frozen selection rule retains a candidate when any of its complete joined
fields has positive native support. Every join remains observable; there is no
ranking or forced winner. Missing exposure supplies no positive evidence,
multiple admitted proposals remain ambiguous, and missing local comparison
operands preserve the earlier absent boundary. An incomplete requested context
index or a falsely identified native occurrence raises an error.

## Replay

With the package and its pinned geometry installed, run the fixed controlled
example on the first eight admitted records from each raw corpus:

```sh
OPENBLAS_NUM_THREADS=1 python -m english_gonol.source_context_run \
  sources/ewt sources/gum new-context-run --records-per-corpus 8
```

This evaluates both fixed proposals `the` and `a`, with center `context`,
intact sibling `the animal`, and active frame `sees [proposal] animal`.
It supplies no answer. These declared constructions are a controlled example,
not an OEWN evaluation or a full-corpus run.

For every proposal in the first eligible gap from an existing native v3
benchmark database:

```sh
OPENBLAS_NUM_THREADS=1 python -m english_gonol.source_context_run \
  sources/ewt sources/gum new-gap-run --records-per-corpus 8 \
  --database english-full.db --jobs 1
```

Record and job limits are explicit positive scope parameters. Larger limits
need their own resource preflight. The output directory must be new. `scope.json`
records the chosen coverage and exact source hashes; `fields.jsonl` streams
every source/path pair and native energy result; `trials.jsonl` records the
complete proposal pool size and all admitted surfaces after construction;
`summary.json` is written only at successful completion. A partially written
directory is incomplete evidence and is not overwritten automatically.

The research API accepts the existing seven-element `_jobs` construction or
the nine-element heat-bound job. It never consumes the two heat fields:

```python
from english_gonol.source_context import records, targets, index, comparisons
contexts = index(records(ewt_folder), targets(job))
for candidate_index, evidence in comparisons(job, contexts):
    field = evidence.field
    print(candidate_index, field.front_energy, field.back_energy, field.supported)
```

`comparisons` streams full field objects without accumulating them.
`evaluate` retains them all for inspection. `select` streams the same actual
construction and returns every positively supported native frame.

## hmmm

- This is the explicit UCNS affine-join and directional-energy candidate,
  not a derivation of a unique ambient metric or a semantic truth condition.
- The source index includes actual closed occurrences. A corpus substring
  that is not already a closed child needs a separate native span-placement
  construction; a text match is not substituted for that geometry.
- The old six exposure totals are retained as independent observations. This
  new operation does not pretend that six marginal counts determine the full
  source contexts or supply missing geometric placement by themselves.
- Dense affine recursion can be expensive. Full 1,470-gap/112,947-proposal
  replay against all source occurrences has not been established by a bounded
  example. Historical corpus results do not transfer to this profile.
