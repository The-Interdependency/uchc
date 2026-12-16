# SPDX-License-Identifier: MPL-2.0
"""Reversible construction of JSON objects from scalars, arrays and named fields.

Object keys are sorted by Unicode spelling. Arrays preserve order and repeated
occurrences. Boolean, integer and finite float values have distinct native tags.
The caller supplies the fields and interprets their domain-specific meaning.
JSON frames bind the native exit direction and keep every interior. This avoids
distributing products of normalized endpoints through deeply nested objects.
"""
import math

import uchc_halving as halving


# Local attribution is not an operand.
PROFILE = "stack.skill-resolver.geometry/1"
BEARING = "exit-heading-v1"


def close_record(record, *, ucns_source_root=None):
    """Close one object to a native root for nesting in a consuming construction."""
    options = {"ucns_source_root": ucns_source_root}
    if type(record) is not dict:
        raise TypeError("skill geometry requires an object at the root")

    leaves = {}
    markers = {}

    def leaf(text):
        if text not in leaves:
            leaves[text] = halving.construct_text(text, source=PROFILE, **options)
        return leaves[text]

    def sequence(kind, children):
        if kind not in markers:
            markers[kind] = halving.construct_glyph(kind, **options)
        return halving.construct_sequence(
            (markers[kind], *children), source=PROFILE, bearing=BEARING, **options
        )

    def close(value):
        # Type tags are native scalar participants. The first letter of an
        # admitted string remains literal even when it is itself a type tag.
        if type(value) is str:
            return leaf("s" + value)
        if type(value) is dict:
            if any(type(key) is not str for key in value):
                raise TypeError("skill object keys must be strings")
            fields = (
                sequence("p", (close(key), close(value[key]))) for key in sorted(value)
            )
            return sequence("o", fields)
        if type(value) is list:
            return sequence("a", (close(item) for item in value))
        if value is None:
            return leaf("n")
        if type(value) is bool:
            return leaf("t" if value else "f")
        if type(value) is int:
            return leaf("i" + str(value))
        if type(value) is float and math.isfinite(value):
            return leaf("d" + value.hex())
        raise ValueError("skill record contains an unsupported JSON value")

    return close(record)


def encode_record(record: dict, *, ucns_source_root=None) -> dict:
    """Close a JSON object. Maps sort Unicode keys; arrays retain occurrence order."""
    options = {"ucns_source_root": ucns_source_root}
    return halving.closed_record(close_record(record, **options), **options)


def _literal(text):
    tag, body = text[0], text[1:]
    if tag == "s":
        return body
    if text in ("n", "t", "f"):
        return {"n": None, "t": True, "f": False}[text]
    if tag == "i":
        number = int(body)
        if str(number) == body:
            return number
    if tag == "d":
        number = float.fromhex(body)
        if math.isfinite(number) and number.hex() == body:
            return number
    raise ValueError("invalid skill literal")


def replay_packet(closed, *, ucns_source_root=None):
    """Replay the current native packet format used by records and their envelopes."""
    if type(closed) is not dict or closed.get("record_version") != 3:
        raise ValueError("skill geometry requires a current UCHC packet")
    return halving.replay_closed(closed, ucns_source_root=ucns_source_root)


def _check_node(node):
    if node.radius != 1:
        raise ValueError("unexpected skill geometry profile or placement radius")


def tagged_parts(node):
    """Recover the marker and ordered native interiors of a tagged sequence."""
    _check_node(node)
    if node.relation != halving.PROFILE + ":sequence" and node.identity not in ("o", "a"):
        raise ValueError("expected a skill sequence")
    marker, *children = node.participants
    if hasattr(marker, "interior") or any(
        not hasattr(child, "interior") or child.direction != child.interior.exit_heading
        for child in children
    ):
        raise ValueError("invalid skill sequence operands or bearing")
    return marker.identity, [child.interior for child in children]


def recover_record(root):
    """Decode object data from a replayed or freshly constructed native root."""
    def recover(node):
        _check_node(node)
        if node.relation == halving.PROFILE + ":text" and node.identity not in ("o", "a"):
            # replay_closed checked the literal against the actual scalar sequence.
            return _literal(node.identity)
        tag, children = tagged_parts(node)
        if tag == "a":
            return [recover(child) for child in children]
        if tag != "o":
            raise ValueError("expected a skill object or array")

        result = {}
        previous = None
        for field in children:
            kind, pair = tagged_parts(field)
            if kind != "p" or len(pair) != 2:
                raise ValueError("expected an ordered key/value pair")
            key = recover(pair[0])
            if type(key) is not str or (previous is not None and key <= previous):
                raise ValueError("skill object keys must be unique strings in canonical order")
            result[key] = recover(pair[1])
            previous = key
        return result

    decoded = recover(root)
    if type(decoded) is not dict:
        raise ValueError("skill geometry root must be an object")
    return decoded


def decode_record(closed, *, ucns_source_root=None) -> dict:
    """Verify a current native packet and recover its record from the closed operands."""
    return recover_record(replay_packet(closed, ucns_source_root=ucns_source_root))
