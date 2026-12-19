# Boolean inheritance for English occurrences

Use the opt-in evaluator on the same masked proposal and HeatMaps as swept_inference. Each metric has its own Boolean permission. The default passes all available parent measurements. A replacement policy applies only at the named incoming edge. Paths are the native occurrence slots for this proposal, never lexical keys.

```python
from english_gonol.inheritance import Policy, evaluate_inheritance

rows = evaluate_inheritance(job, maps, edges={(3,): Policy(phase=False)})
for row in rows:
    if row is None:
        continue
    for occurrence in row.root.walk():
        if occurrence.carries("twist"):
            for source, angles in occurrence.inherited["twist"]:
                print(occurrence.path, source, angles)
```

The centered star is (), its center is (1,), each sibling is (2, i) and the active definition is (3,). Append zero-based child slots through words and glyphs. The center remains an embedded origin. Arity excludes its zero-radius spoke. Coincident siblings keep distinct slots. Choose a single candidate when an edge is specific to that candidate. An unknown edge raises on an eligible geometry. A missing comparison yields None.

## Rule

For each metric separately, an enabled edge carries the parent's inherited values followed by its local measurement when defined. A disabled edge carries an empty tuple. The child retains its own local measurements and can originate a new chain. An unavailable measurement adds nothing and does not erase earlier values. Only literal booleans are accepted. A zero count, zero turn or empty positive support remains a measured value. The Boolean returned by carries indicates availability. It makes no assertion about that value's sign or relevance.

| Permission | Local measurement, in its original frame |
|---|---|
| heat | Six EWT/GUM direct, center and inherited counts at the attachment, including direct-only definition span. No artificial enclosing total. |
| orientation | Ordered native spoke turns, including zero |
| phase | Direction of the actual three-carrier complex field; exact cancellation has no defined phase |
| chirality | UCNS sector handedness, including neutral sectors |
| radius | Native radial coordinates |
| twist | Finite unsigned walk dihedrals in radians |
| ray_incidence | Exact native rays coincident with the ordered exit; unordered stars use all local pairs |
| near_incidence | Noncoincident native rays within the existing one-position angular cone in all native dimensions |
| interference | Three-carrier complex sum on every recursive interior and primitive contribution, measured before support |
| space_support | Existing transported chart intervals on definition/star; native local SPACE intervals on each lower interior and primitive ray |
| arity | Number of radial operands, zero at primitives |
| depth | Number of enclosing steps from the centered star |
| curvature | Discrete walk bends in radians |
| symmetry | Carrier rotations/reflections that preserve the complete native normal coordinates, radius and multiplicity |

A missing local key denotes no applicable observation. A partly degenerate angle sequence retains None at undefined positions. No walk is imposed on an unordered star. Ordered incidence excludes the exit itself. Native ray comparisons use the actual local origin and all native directions. They do not claim transported cross-chart affine incidence without a declared frame transport. Fields use the existing observer, chart, lane and draw axes. The full field and all SPACE chart sets remain accessible on the evaluation. Every lower interior exposes the producer's cached native field in its own exit observer; primitives expose the producer's individual contributions, including their incoming walk segments. Lower SPACE intervals use their local chart; a primitive SPACE interval measures its native origin ray. Window and comparison charts overlap the definition. They stay separate to avoid duplicating ancestry. Native interiors remain in geometry.

The permissions operate on propagation to constituents. They leave the underlying heat tables, draws, geometric construction and historical inference untouched. For example, disabling heat blocks access through inherited["heat"] across that edge. It does not remove corpus exposure already encoded in a native field. Nothing in this protocol selects answers or fuses channels. Choose channel=None for aggregate spin and SPACE or 0 through 5 in EWT then GUM order, direct, center and inherited per corpus. The heat observation always retains all six counts.

This module requires UCNS native_observables and ComplexSweep.occurrence_fields as well as the existing local shape and SPACE-cell operations. Recheck chart ordering and occurrence paths when changing that dependency. Run on bounded pools because each result retains geometry, arrays and chart intervals.


## Measurement profiles

The default `measurement_profile="native"` derives phase from the actual complex
field at each occurrence. A zero field has undefined phase: an all-zero field
adds no local phase measurement, and zero components in a partly defined field
are represented by nonfinite entries that never satisfy the nonzero predicate.
The geometry and field remain present; no mass is deleted to manufacture a phase.
`sampled_rotation` remains available in local diagnostics so the configuration
samples are not lost or misidentified as intrinsic phase.

`measurement_profile="historical"` reproduces the earlier measurement profile:
planar symmetry, polar incidence, sampled-rotation phase and ancestor-only
interference/SPACE observations. It is an explicit comparison control, not the
default. Both profiles leave the original coherent/SPACE support widths intact.
Native-preserving carrier symmetry is a restricted group observation, not a
claim to enumerate every orthogonal automorphism of a native frame. The metrics
remain individually inherited measurements; no undefined law is supplied to
turn their heterogeneous units into a shared fourteen-channel wave.
