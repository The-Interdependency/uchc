"""English construction with decreasing corpus frequency widdershins from SPACE."""
# === MODULE_BUILD ===
# id: english_frequency_widdershins
# module_kind: language-profile
# public_surface: PROFILE, CLOCKWISE, construct_text, construct_sequence, replay_closed
# === END MODULE_BUILD ===
# === CONTRACTS ===
# id: english_ranked_widdershins
# given: the pinned 235-character English inventory
# then: preserve SPACE and rank characters by decreasing corpus frequency
# === END CONTRACTS ===
from functools import partial

import uchc_halving as halving
from uchc_halving.cli import main as _cli

from .unicode_construction import _inventory

_PROFILE = _inventory(descending=True, reverse=True)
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


def closed_record(obj, *, ucns_source_root=None):
    """Emit only geometry that can be recovered without the original operands."""
    if not isinstance(obj, _native(ucns_source_root).attachment_stack.DiskStack):
        raise TypeError('ENGLISH_DISC_STACK_REQUIRED')
    geometry = obj.record()
    replay_closed(geometry, ucns_source_root=ucns_source_root)
    return geometry


replay_closed = partial(halving.recover_geometry, profile=_PROFILE)


def main(argv=None):
    return _cli(argv, profile=_PROFILE)
