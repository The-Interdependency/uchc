"""Compare candidate and nearest intact run interiors on demand."""
# === MODULE_BUILD ===
# id: english_geometric_attention
# module_kind: inference
# public_surface: attend
# === END MODULE_BUILD ===
# === CONTRACTS ===
# id: gap_comparison
# given: candidate and intact left and right run interiors only
# then: measure exact contact or repeated signed difference without consulting answer
# === END CONTRACTS ===
from ucns.attention import compare
from ucns.shape import inspect
from .lexical_grid import surfaces


GATES = ("contact", "common", "repeat", "sector", "mirror", "congruent",
         "projected", "boundary", "bilateral", "axis")


def attend(candidate, left, right):
    """Use the facing neighbors, with no synthetic boundary for a missing side."""
    a = next((x for x in reversed(left) if not surfaces(x).isspace()), None)
    b = next((x for x in right if not surfaces(x).isspace()), None)
    if a is None and b is None:
        return ()
    before = compare(a, candidate) if a is not None else None
    after = compare(candidate, b) if b is not None else None
    paired = before is not None and after is not None
    shape, tree = inspect(compare(before, after) if paired else before or after)
    gates = []
    if shape.contact:
        gates.append('contact')
    if paired and shape.common:
        gates.append('common')
    if paired and shape.differences:
        gates.append('repeat')
    sides = tree['children'] if paired else (tree,)
    for key, gate in [('motifs','sector'), ('reflected','mirror'),
                      ('congruent','congruent'), ('projected','projected')]:
        if any(side[key] for side in sides):
            gates.append(gate)
    if any(aligned for side in sides for _,_,aligned in side['boundaries']):
        gates.append('boundary')
    if paired and tree['motifs']:
        gates.append('bilateral')
    if any(side['children'][0]['symmetry'][-1] and
           set(side['children'][0]['symmetry'][-1]).intersection(side['children'][1]['symmetry'][-1])
           for side in sides):
        gates.append('axis')
    return tuple(gates)
