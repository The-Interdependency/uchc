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
| phase | Canonical view's local SPACE rotor samples, including locked draw |
| chirality | UCNS sector handedness, including neutral sectors |
| radius | Native radial coordinates |
| twist | Finite unsigned walk dihedrals in radians |
| ray_incidence | Number of earlier coincident polar headings at the ordered exit |
| near_incidence | Strictly noncoincident earlier headings within the existing one-position cone |
| interference | Three-carrier complex sum before support on definition and star charts |
| space_support | Transported full, transported cold and untransported full intervals on definition and star charts |
| arity | Number of radial operands, zero at primitives |
| depth | Number of enclosing steps from the centered star |
| curvature | Discrete walk bends in radians |
| symmetry | UCNS planar rotation and reflection offsets with radius and multiplicity preserved |

A missing local key denotes no applicable observation. A partly degenerate angle sequence retains None at undefined positions. No walk is imposed on an unordered star. Polar incidence excludes the exit itself and uses the local SPACE chart. It does not establish full affine incidence. Fields use the existing observer, chart, lane and draw axes. The full field and all SPACE chart sets remain accessible on the evaluation. Window and comparison charts overlap the definition. They stay separate to avoid duplicating ancestry. Native interiors remain in geometry.

The permissions operate on propagation to constituents. They leave the underlying heat tables, draws, geometric construction and historical inference untouched. For example, disabling heat blocks access through inherited["heat"] across that edge. It does not remove corpus exposure already encoded in a native field. Nothing in this protocol selects answers or fuses channels. Choose channel=None for aggregate spin and SPACE or 0 through 5 in EWT then GUM order, direct, center and inherited per corpus. The heat observation always retains all six counts.

This module uses UCNS 85d3e3974efe2730690c9222d5fe002869337891 internals for local shape and SPACE cells. Recheck chart ordering and occurrence paths when changing that dependency. Run on bounded pools because each result retains geometry, arrays and chart intervals.
