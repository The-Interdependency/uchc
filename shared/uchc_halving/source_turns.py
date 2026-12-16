# === MODULE_BUILD ===
# id: uchc_source_turns
#   module_name: source_turns
#   module_kind: adapter
#   summary: exact physical Unicode occurrences
#   owner: Erin Spencer
#   public_surface: turns, recover
#   internal_surface: UCNS scalar bearings
#   auth_boundary: no authentication
#   storage_boundary: memory only
#   network_boundary: none
#   user_data_boundary: local
#   admin_only: false
#   tests: none
#   rollout: source profile v2
#   rollback: use the previous producer for v1 files
# === END MODULE_BUILD ===
# === CONTRACTS ===
# id: source_turn_inverse
#   given: ordered exact SPACE-relative turns
#   then: recover UTF-8 without a scalar registry or stored spelling
# === END CONTRACTS ===
"""Physical source geometry for callers that verify the UCNS module pin."""
from fractions import Fraction


def turns(text):
    from ucns.scalar_bearing import unicode_scalar_turn
    return [[t.numerator, t.denominator] for t in map(unicode_scalar_turn, text)]


def recover(rows):
    from ucns.scalar_bearing import scalar_from_turn
    if type(rows) is not list:
        raise ValueError("ordered turns required")
    chars = []
    for pair in rows:
        if (type(pair) is not list or len(pair) != 2 or any(type(n) is not int for n in pair)
                or not 0 <= pair[0] < pair[1]):
            raise ValueError("invalid exact turn")
        turn = Fraction(*pair)
        if turn.denominator != pair[1]:
            raise ValueError("unreduced turn")
        chars.append(scalar_from_turn(turn))
    return "".join(chars).encode("utf-8")
