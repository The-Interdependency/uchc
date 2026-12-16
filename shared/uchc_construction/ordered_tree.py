# ratios: loc_comments=79:11 imports_exports=3:5 calls_definitions=47:11
"""Ordered tuple/scalar construction for UCHC program profiles.

The wire format was qualified in Stack's research/rust-gonol/rust_gonol/ordered_ir.py
at 1a5f433f03b4a603776bb1b5187f4005c4fb7119. Each child has its own source
address. A sequence starts with a spelling marker even when it has no children.
"""
from hashlib import sha256
import json

import uchc_halving as halving

__all__ = ("TreeDigestMismatch", "close_tree", "recover_tree", "tree_bytes")


class TreeDigestMismatch(ValueError):
    """The tree recovered from native geometry differs from its declared typed digest."""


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
    digest = sha256(tree_bytes(tree)).hexdigest()
    native = {"ucns_source_root": ucns_source_root}

    def build(part, address):
        if not isinstance(part, tuple):
            return halving.construct_text(_spelling(part), source=address, **native)
        children = [halving.construct_text("tuple", source=f"{address}/kind", **native)]
        for position, child in enumerate(part):
            children.append(build(child, f"{address}/{position}"))
        return halving.construct_sequence(tuple(children), source=address, **native)

    frame = build(tree, profile)
    return dict(profile=profile, tree_sha256=digest, closed_receipt=halving.archive_key(frame, **native),
                closed=halving.closed_record(frame, **native))


def recover_tree(receipt, profile, *, ucns_source_root=None):
    """Reopen the verified native object and validate its profile and occurrence paths."""
    _profile_name(profile)
    keys = {"profile", "tree_sha256", "closed", "closed_receipt"}
    if not isinstance(receipt, dict) or receipt.keys() != keys or receipt["profile"] != profile:
        raise ValueError("unexpected ordered-tree receipt fields or profile")

    def check_address(frame, address):
        if frame.source != address or frame.radius != 1:
            raise ValueError("ordered tree occurrence has the wrong source address or radius")

    def read(frame, address):
        check_address(frame, address)
        if frame.relation == halving.PROFILE + ":text":
            value = json.loads(frame.identity)
            _validate(value)
            if _spelling(value) != frame.identity:
                raise ValueError("noncanonical ordered-tree scalar spelling")
            return value
        # replay_closed checks that this is an ordinal sequence, including its
        # native identity and all reachable objects. The tree adds its own grammar.
        children = frame.participants
        if not children or any(getattr(child, "bearing", None) != "root-endpoint-v1"
                               for child in children):
            raise ValueError("ordered tree requires closed children at root-endpoint bearings")
        marker = children[0].interior
        check_address(marker, f"{address}/kind")
        if marker.relation != halving.PROFILE + ":text" or marker.identity != "tuple":
            raise ValueError("ordered tree sequence requires its tuple marker")
        return tuple(read(child.interior, f"{address}/{i}") for i, child in enumerate(children[1:]))

    try:
        root = halving.replay_closed(receipt["closed"], ucns_source_root=ucns_source_root)
        if receipt["closed"]["graph"]["root"] != receipt["closed_receipt"]:
            raise ValueError("ordered tree root digest mismatch")
        tree = read(root, profile)
    except (KeyError, TypeError, AttributeError, IndexError) as exc:
        raise ValueError("malformed ordered-tree construction") from exc
    if sha256(tree_bytes(tree)).hexdigest() != receipt["tree_sha256"]:
        raise TreeDigestMismatch("ordered tree typed digest mismatch")
    return tree
# ratios: loc_comments=79:11 imports_exports=3:5 calls_definitions=47:11
