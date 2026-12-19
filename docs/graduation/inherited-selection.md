# English Boolean selection

This opt-in experiment extends [Boolean inheritance](boolean-inheritance.md) to the admission of whole proposals. The original experiments remain available through the explicit historical measurement profile.

```python
from english_gonol.inheritance import METRICS, Policy
from english_gonol.inherited_selection import combinations, select

only_twist = Policy(**{k: k == 'twist' for k in METRICS})
available = select(job, maps, policy=only_twist, rule='available')
nonzero = select(job, maps, policy=only_twist, rule='nonzero')
for enabled, available_frames, nonzero_frames in combinations(job, maps):
    pass  # Consume the two sets of intact native frames here.
```

Use a masked job from joint_inference._proposals and its matching HeatMaps. Include all proposals when judging uniqueness. For one configured run use select. For all settings reuse combinations. Both default to signed support from the canonical three-carrier aggregate, with the same 128 sampled configurations and locked observation. Choose space_full for transported SPACE admission or another NAMES entry for the other native modes. Supply channel 0 through 5 for a single heat coordinate. Policy() enables all fourteen permissions. A missing comparison never admits a proposal.

## Rule and scope

1. Require positive support in the selected native mode. Preserve the directed candidate pool, three complete carrier reconstructions, recursive interiors, SPACE, center, siblings, occurrence slots, heat attachments and canonical SPACE controls.
2. Follow the active definition to its masked word, then every terminal primitive occurrence through its complete recursive interior. Only enclosing measurements carried along that occurrence's path participate. No measurement of an unrelated sibling is borrowed. The enclosing star itself includes siblings. Windows and local comparisons remain part of the underlying native sweeps.
3. For **available**, each enabled metric must have reached the primitive. For **nonzero**, at least one defined value of each enabled metric must be nonzero along that primitive's inherited chain. Witnesses for different metrics may come from different ancestors. Every primitive of the proposed word must pass. Nested constituents retain their own ancestral paths; the candidate passes only when every terminal occurrence passes.
4. Return all surviving frames unchanged. No winner is picked from an ambiguous result. Evaluate correctness separately after admission. Empty, unique correct, unique wrong and ambiguous are distinct outcomes.

The numeric rule takes any nonzero component of the existing heat tuple, turns, handedness, radius, finite dihedrals, finite bends, incidence counts, arity or depth. Undefined angles never qualify. A phase is nonzero when any defined native field direction differs from the identity direction. Undefined phase components never qualify. A complex field qualifies when any component differs from zero. A nonempty heated, transported SPACE interval on an enclosing chart qualifies. A reflection, including reflection at zero offset, or a nonzero symmetry rotation qualifies. An identity rotation alone does not. Local orientation zero remains geometric SPACE throughout.

The inherited SPACE condition differs from selecting the space_full support mode. The former can be satisfied by one enclosing chart. The latter requires common support through all charts. The nonzero field predicate is also distinct from coherent positive support. The former includes both quadratures. The latter follows the existing producer's sign test.

## Exhaustive comparison

Bit i is METRICS[i], starting with heat at bit zero. For a candidate, let A contain the metrics carried to every focused primitive, and V the metrics with a nonzero witness for every focused primitive. V is a subset of A. For enabled set S, the two conditions are S ⊆ A and S ⊆ V. With S empty the native support decision is unchanged. Independent uniform permissions only suppress the disabled measurement chains. Enabled chains are identical to their all-on versions. Consequently both masks can be computed once per candidate and checked against all 16,384 subsets exactly. This equivalence does not assert that changing heat, drawing new rotations, or disabling a native construction gives the same field.

No similarity function, tuned cutoff, semantic label, extra phase, weight, vote or construction receipt participates. These settings change admission after the existing native sweeps. They do not change how those sweeps construct fields. The reference implementation retains complete occurrence trees and is intended for bounded pools. Large comparisons can stream a job at a time and group policies that have the same truth table on the observed masks.

The default native profile measures lower-scale fields directly and uses native-preserving carrier symmetry and full-dimensional local ray comparisons. Supply `measurement_profile="historical"` to reproduce the earlier Boolean experiment; this option is threaded through `candidates`, `select` and `combinations`. Changing the measurement profile can change Boolean admission while preserving the underlying coherent and SPACE support values.


## Exact execution without full measurement-tree retention

`candidates` runs the complete native sweeps first, then computes the local
observations only on ancestors of the candidate's terminal occurrences. It
folds each ancestor's available/nonzero bits into the path by union and takes
the intersection over terminals. This is the same predicate as the reference;
it does not omit geometric operands from the native sweeps. Unrelated sibling
measurements are not borrowed by either path. Immutable structural observations
are cached by their complete native frame and measurement profile, with a bound
of 4,096 entries. Spin fields, heat attachments and observer-dependent values
are not taken from that structural cache.

`reference_candidates` retains and inspects the complete occurrence trees for
independent equivalence checks. Neither fast path nor reference infers Boolean
phase or interference from positive support widths. Both read the actual native
field. All 16,384 uniform metric subsets reuse these verified masks; no extra
native run is required for a different enabled subset.

The separate [complete-native inference](complete-native-inference.md) entrypoint
adds a static full-vector five-channel primary while retaining this historical
API, its signed default and all seventeen original mode positions.
