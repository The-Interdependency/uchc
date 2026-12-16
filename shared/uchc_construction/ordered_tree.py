# ratios: loc_comments=79:11 imports_exports=3:5 calls_definitions=47:11
"""Ordered tuple/scalar construction for UCHC program profiles.

The wire format was qualified in Stack's research/rust-gonol/rust_gonol/ordered_ir.py
at 1a5f433f03b4a603776bb1b5187f4005c4fb7119. Child positions follow the local radii. A sequence starts with a spelling marker even when it has no children.
"""
import json

import uchc_halving as halving

__all__ = ("close_tree", "recover_tree", "tree_bytes")


def _check_string(value):
    try:
        value.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise ValueError("ordered tree strings must contain Unicode scalars") from exc


def _validate(value):
    if isinstance(value, tuple):
        for child in value:
            _validate(child)
    elif type(value) is str:
        _check_string(value)
    elif type(value) is int:
        if not 0 <= value < 2**64:
            raise ValueError("ordered tree integer outside unsigned 64-bit domain")
    elif type(value) is not bool:
        raise ValueError("expected a tuple, string, boolean or unsigned 64-bit integer")


def _profile_name(profile):
    if type(profile) is not str or not profile:
        raise ValueError("an ordered tree requires a nonempty profile name")
    _check_string(profile)


def _spelling(value):
    return json.dumps(value, separators=(",", ":"), ensure_ascii=True, allow_nan=False)


def tree_bytes(tree):
    """Encode the admitted tree, preserving the distinction between 1 and true."""
    _validate(tree)
    return _spelling(tree).encode("ascii")


def close_tree(tree, profile, *, ucns_source_root=None):
    """Close each ordered occurrence through the native ordinal-halving constructor."""
    _profile_name(profile)
    _validate(tree)
    native = {"ucns_source_root": ucns_source_root}

    def build(part):
        if not isinstance(part, tuple):
            return halving.construct_text(_spelling(part), **native)
        children = (halving.construct_text("tuple", **native), *(build(child) for child in part))
        return halving.construct_sequence(children, **native)

    return dict(profile=profile, closed=halving.closed_record(build(tree), **native))


def recover_tree(packet, profile, *, ucns_source_root=None):
    """Read nested unit frames. A typed tuple begins with its literal marker."""
    _profile_name(profile)
    if type(packet) is not dict or packet.keys() != {"profile","closed"} or packet["profile"] != profile:
        raise ValueError("unexpected ordered-tree fields or profile")

    def read(frame):
        if frame.radius != 1:
            raise ValueError("nonunit ordered-tree radius")
        if frame.relation == halving.PROFILE + ":text":
            value = json.loads(frame.identity)
            _validate(value)
            if _spelling(value) != frame.identity:
                raise ValueError("noncanonical ordered-tree scalar spelling")
            return value
        children = frame.participants
        if not children or any(getattr(child, "bearing", None) != "root-endpoint-v1"
                               for child in children):
            raise ValueError("ordered tree requires closed children at root-endpoint bearings")
        marker = children[0].interior
        if marker.radius != 1 or marker.relation != halving.PROFILE + ":text" or marker.identity != "tuple":
            raise ValueError("ordered tree sequence requires its tuple marker")
        return tuple(read(child.interior) for child in children[1:])

    return read(halving.replay_closed(packet["closed"], ucns_source_root=ucns_source_root))
