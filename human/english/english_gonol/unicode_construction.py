# ratios: loc_comments=56:26 imports_exports=6:5 calls_definitions=29:7
"""English UTF-8 character placement. Run python -m english_gonol "e të"."""
# === MODULE_BUILD ===
# id: english_frequency_even
#   module_name: unicode_construction
#   module_kind: language-profile
#   summary: bind the EWT and written GUM character order to the UCNS ordinal carrier
#   owner: The-Interdependency/uchc
#   public_surface: PROFILE, CLOCKWISE, authority, read_geometry, construct_glyph, construct_text, construct_sequence, resultant, additive_resultant, closed_record, replay_closed, main
#   internal_surface: _inventory, _PROFILE
#   auth_boundary: English selects the order. UCNS supplies turns and disc construction.
#   storage_boundary: read-only packaged aggregate inventory
#   network_boundary: none
#   user_data_boundary: no query text is added to the inventory
#   admin_only: false
#   tests: compare all 235 native glyph turns to the selected inventory and replay nested sequences
#   rollout: English text, sequences and punctuation
#   rollback: select uchc_halving for the previous scalar profile
#   requires: uchc_recursive_halving, uchc_named_angular_carrier
# === END MODULE_BUILD ===
# === CONTRACTS ===
# id: english_frequency_even_235
#   given: the frozen English Web Treebank and written GUM counts
#   then: rank non-SPACE characters once, alternating sides, and bind each to its exact UCNS turn
# === END CONTRACTS ===
from functools import partial
from hashlib import sha256
from importlib.resources import files
import json

import uchc_halving as halving
from uchc_halving.cli import main as _cli

UCNS_COMMIT = halving.UCNS_COMMIT
_INVENTORY_SHA256 = '7e275c419d9d226e05d7d6eaa5bcabffbebc6c43ffb151a517f25577dbaca4f7'


def _inventory(*, descending=False, reverse=False):
    content = files('english_gonol.data').joinpath('frequency_even_235.json').read_bytes()
    if sha256(content).hexdigest() != _INVENTORY_SHA256:
        raise ValueError('ENGLISH_FREQUENCY_INVENTORY_DRIFT')
    data = json.loads(content)
    counts = {bytes.fromhex(key).decode('utf-8'): a + b for key, a, b, _ in data['rows']}
    ewt, gum = data['sources']
    corpus = f"{ewt['name']} + written {gum['name']} (GUM)"
    if descending:
        order = tuple(sorted(counts, key=lambda c: (-counts[c], c.encode('utf-8'))))
        if len(order) != 235 or order[0] != ' ':
            raise ValueError('ENGLISH_CLOCKWISE_INVENTORY_MISMATCH')
        if reverse:
            order = order[:1] + order[:0:-1]
        return halving.BearingProfile(
            'english.frequency-widdershins.ewt-gum-written-235/1' if reverse else 'english.frequency-clockwise.ewt-gum-written-235/1',
            'Widdershins by descending frequency' if reverse else 'Clockwise by descending frequency', corpus, _INVENTORY_SHA256, order)
    del counts[' ']
    ranked = sorted(counts, key=lambda c: (-counts[c], c.encode('utf-8')))
    slots = [' '] + [None] * 234
    for i, char in enumerate(ranked):
        right = i % 2
        start = data['right_start'] if right else data['left_start']
        step = 1 + (start - 1 + data['stride'] * (i // 2)) % 117
        slots[step if right else -step] = char
    if (None in slots or len(ranked) != 234
            or any(slots[k].encode() != bytes.fromhex(key) for key, _, _, k in data['rows'])
            or sha256(''.join(slots).encode()).hexdigest() != data['clockwise_utf8_sha256']):
        raise ValueError('ENGLISH_FREQUENCY_ORDER_MISMATCH')
    return halving.BearingProfile(data['profile'], data['name'], corpus, _INVENTORY_SHA256, tuple(slots))


_PROFILE = _inventory()
PROFILE = _PROFILE.identifier
CLOCKWISE = _PROFILE.clockwise
authority = partial(halving.authority, profile=_PROFILE)
_native = partial(halving._native, profile=_PROFILE)
read_geometry = partial(halving.read_geometry, profile=_PROFILE)
construct_glyph = partial(halving.construct_glyph, profile=_PROFILE)
construct_text = partial(halving.construct_text, profile=_PROFILE)
construct_sequence = partial(halving.construct_sequence, profile=_PROFILE)


resultant = partial(halving.resultant, profile=_PROFILE)
additive_resultant = partial(halving.additive_resultant, profile=_PROFILE)


closed_record = partial(halving.closed_record, profile=_PROFILE)


def _replay_closed(record, *, ucns_source_root=None, profile):
    """Read native local rays; retain read-only replay of older origin products."""
    if isinstance(record, dict) and 'record_version' not in record and 'profile' not in record:
        return halving.recover_geometry(record, ucns_source_root=ucns_source_root, profile=profile)
    return halving.replay_closed(record, ucns_source_root=ucns_source_root, profile=profile)


replay_closed = partial(_replay_closed, profile=_PROFILE)


def main(argv=None):
    return _cli(argv, profile=_PROFILE)


if __name__ == '__main__':
    main()
# ratios: loc_comments=56:26 imports_exports=6:5 calls_definitions=29:7
