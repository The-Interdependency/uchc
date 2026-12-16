# ratios: loc_comments=45:31 imports_exports=4:2 calls_definitions=17:2
# === MODULE_BUILD ===
# id: uchc_archive_vector_reader
#   module_name: _archive
#   module_kind: adapter
#   summary: verify historical wire vectors after graph validation
#   owner: Erin Spencer
#   public_surface: historical_endpoint
#   internal_surface: archived factor spelling
#   auth_boundary: no authentication
#   storage_boundary: memory only
#   network_boundary: none
#   user_data_boundary: local
#   admin_only: false
#   tests: none
#   rollout: historical v2 replay only
#   rollback: disable historical replay
# === END MODULE_BUILD ===
# === CONTRACTS ===
# id: uchc_archive_vector_check
#   given: historical v2 scalar stacks in verified topological order
#   then: reconstruct only their old endpoint serialization for comparison
# === END CONTRACTS ===
"""Verify historical v2 wire vectors only through replay_closed.

The old format serializes keys as symbolic factors. Never use them to
construct the current geometry.
"""
from collections import Counter
from fractions import Fraction


def historical_endpoint(graph, scalar_turn):
    """Reproduce obsolete vector spelling from already verified nodes."""
    exits = {}
    for node in graph["nodes"]:
        body = node["construction"]
        turn, factors, terms = Fraction(), Counter(), Counter()
        parts = body["participants"]
        for i, part in enumerate(parts):
            if part["kind"] == "scalar":
                turn += scalar_turn(part["identity"])
            elif part["bearing"] == "exit-heading-v1":
                t, f = exits[part["interior"]]
                turn += t
                factors.update(f)
            else:
                factors[part["interior"]] += 1
            turn %= 1
            if node["receipt"] == graph["root"]:
                key = turn, tuple(sorted(factors.items()))
                terms[key] += Fraction(*body["radius"]) / (1 << (len(parts) - i))
        exits[node["receipt"]] = turn, factors
        if node["receipt"] == graph["root"]:
            return [{"direction": {"turn": [t.numerator, t.denominator],
                                   "unit_endpoints": [list(pair) for pair in f]},
                     "coefficient": [r.numerator, r.denominator]}
                    for (t, f), r in sorted(terms.items())]
    raise ValueError("MISSING_ARCHIVE_ROOT")
