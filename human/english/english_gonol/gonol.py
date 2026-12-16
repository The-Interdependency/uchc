"""English candidate closures on native UCHC text and ordered interiors.

Source IDs, declared linguistic relations and scale names remain annotations.
The frame can be read without them. It makes no claim to infer their meaning.
"""
from __future__ import annotations

from collections.abc import Mapping as RuntimeMapping
from dataclasses import dataclass
import uchc_halving as h
from hashlib import sha256
import json
from types import MappingProxyType
from typing import Any, Mapping, Sequence


CONSTRUCTOR_ID = "edcm.gonol"
CONSTRUCTOR_VERSION = "v2"
PINNED_PUBLIC_GONOL_SHA256 = (
    "55d10c84529a4d7bc7714786357e977b68d9df2ac3f73d20e229580b552c2ef5"
)
STANDING = "implemented-candidate"
SELECTION_EFFECT = "none"

NONCLAIMS: tuple[str, ...] = (
    "not selected canon",
    "not EDCM measurement validity",
    "not a mandatory character-word-definition-recursive ladder",
    "not complete English morphology law",
    "not a UCNS geometric function operation",
    "not METAPAT canon promotion",
)

HMMM: tuple[str, ...] = (
    "exact UCNS geometric operation of each Public Gonol function position",
    "which scales and relations, if any, are later selected",
    "source-supported complete English morphology law",
)


class GonolConstructionError(RuntimeError):
    """Fail-closed constructor error."""


@dataclass(frozen=True, slots=True)
class ScaleOptionSet:
    """Frozen options for one admissible gonol scale."""

    scale: str
    option_set_id: str
    source_policy: str
    participant_policy: str
    relation_policy: str
    default_relation: str | None
    closure_policy: str
    arity_policy: str
    geometry_policy: str
    carried_option_policy: str


_SCALE_OPTION_SETS: dict[str, ScaleOptionSet] = {
    "character": ScaleOptionSet(
        scale="character",
        option_set_id="edcm.gonol.scale.character/v1",
        source_policy="exactly-one-unicode-scalar",
        participant_policy="none",
        relation_policy="declared-default",
        default_relation="admitted-character",
        closure_policy="close-one-source-unit",
        arity_policy="no-closed-participants",
        geometry_policy="observe-explicit-public-gonol-position-if-supplied",
        carried_option_policy="none",
    ),
    "word": ScaleOptionSet(
        scale="word",
        option_set_id="edcm.gonol.scale.word/v1",
        source_policy="exact-source-string-or-closed-participants",
        participant_policy="any-closed-gonols-without-reopening",
        relation_policy="caller-supplied-or-declared-default",
        default_relation="word-closure",
        closure_policy="close-declared-word-scale-object",
        arity_policy="any-closed-participants-or-source",
        geometry_policy="observe-explicit-public-gonol-positions-if-supplied",
        carried_option_policy="declared-on-closed-gonol",
    ),
    "suffix": ScaleOptionSet(
        scale="suffix",
        option_set_id="edcm.gonol.scale.suffix/v1",
        source_policy="exact-source-string",
        participant_policy="none",
        relation_policy="declared-default",
        default_relation="suffix-form",
        closure_policy="close-declared-suffix-scale-object",
        arity_policy="no-closed-participants",
        geometry_policy="observe-explicit-public-gonol-positions-if-supplied",
        carried_option_policy="declared-on-closed-suffix-gonol",
    ),
    "suffix-coupling": ScaleOptionSet(
        scale="suffix-coupling",
        option_set_id="edcm.gonol.scale.suffix-coupling/v1",
        source_policy="optional-exact-source-evidence",
        participant_policy="closed-base-and-closed-suffix-without-reopening",
        relation_policy="caller-supplied-or-declared-default",
        default_relation="suffix-coupling",
        closure_policy="close-relation-over-atomic-base-and-suffix",
        arity_policy="exactly-two-ordered-base-and-suffix",
        geometry_policy="observe-explicit-public-gonol-positions-if-supplied",
        carried_option_policy="consume-carried-options-from-suffix-participant",
    ),
    "definition": ScaleOptionSet(
        scale="definition",
        option_set_id="edcm.gonol.scale.definition/v1",
        source_policy="exact-source-string-or-closed-participants",
        participant_policy="any-closed-gonols-without-reopening",
        relation_policy="caller-supplied-or-declared-default",
        default_relation="definition-evidence",
        closure_policy="close-declared-definition-scale-object",
        arity_policy="any-closed-participants-or-source",
        geometry_policy="observe-explicit-public-gonol-positions-if-supplied",
        carried_option_policy="declared-on-closed-gonol",
    ),
    "recursive": ScaleOptionSet(
        scale="recursive",
        option_set_id="edcm.gonol.scale.recursive/v1",
        source_policy="optional-exact-source-evidence",
        participant_policy="any-closed-gonols-without-reopening",
        relation_policy="caller-supplied-required",
        default_relation=None,
        closure_policy="close-relation-over-atomic-participants",
        arity_policy="minimum-two-closed-participants",
        geometry_policy="observe-explicit-public-gonol-positions-if-supplied",
        carried_option_policy="declared-on-closed-gonol",
    ),
}
SCALE_OPTION_SETS: Mapping[str, ScaleOptionSet] = MappingProxyType(_SCALE_OPTION_SETS)


@dataclass(frozen=True, slots=True)
class ClosedGonol:
    """Closed gonol value. Atomic identity participates; internals remain recoverable."""

    occurrence: int
    scale: str
    option_set_id: str
    relation: str
    source_id: str
    source_units: tuple[str, ...]
    source_characters: tuple["ClosedGonol", ...]
    participants: tuple["ClosedGonol", ...]
    carried_options: tuple[tuple[str, str], ...]
    frame: Any

    def geometry(self):
        return h.closed_record(self.frame)


def _frame(units, participants):
    if not participants:
        return h.construct_text("".join(units))
    children = tuple(p.frame for p in participants)
    if units:
        children = (h.construct_text("".join(units)), *children)
    return h.construct_sequence(children, bearing="exit-heading-v1")


def _option_set(scale: str) -> ScaleOptionSet:
    if not isinstance(scale, str) or not scale:
        raise GonolConstructionError("scale must be a non-empty string")
    try:
        return SCALE_OPTION_SETS[scale]
    except KeyError as exc:
        allowed = ", ".join(sorted(SCALE_OPTION_SETS))
        raise GonolConstructionError(f"scale must be one of: {allowed}") from exc


def _require_text(value: str, *, field: str, allow_empty: bool = False) -> str:
    if not isinstance(value, str):
        raise GonolConstructionError(f"{field} must be an exact Unicode string")
    if not allow_empty and not value:
        raise GonolConstructionError(f"{field} must be a non-empty string")
    for character in value:
        codepoint = ord(character)
        if 0xD800 <= codepoint <= 0xDFFF:
            raise GonolConstructionError(f"{field} contains a surrogate code point")
    return value


def _source_units(source: str | None, *, options: ScaleOptionSet) -> tuple[str, ...]:
    if source is None:
        return ()
    text = _require_text(source, field="source", allow_empty=False)
    units = tuple(text)
    if options.scale == "character" and len(units) != 1:
        raise GonolConstructionError("character scale closes exactly one Unicode scalar")
    # Whitespace is not a destructive parsing boundary: it is admitted as exact
    # source units and participates in the construction like every other
    # Unicode scalar (SPACE is the Public Gonol origin glyph).
    return units


def _closed_participants(participants: Sequence[ClosedGonol] | None) -> tuple[ClosedGonol, ...]:
    if participants is None:
        return ()
    if not isinstance(participants, Sequence) or isinstance(participants, (str, bytes)):
        raise GonolConstructionError("participants must be an ordered sequence of closed gonols")
    closed = tuple(participants)
    for item in closed:
        if not isinstance(item, ClosedGonol):
            raise GonolConstructionError("participants must already be closed gonols")
        _validate_closed_gonol(item)
    return closed


def _carried_option_pairs(
    carried_options: Sequence[Sequence[str]] | None,
) -> tuple[tuple[str, str], ...]:
    if carried_options is None:
        return ()
    if not isinstance(carried_options, Sequence) or isinstance(carried_options, (str, bytes)):
        raise GonolConstructionError("carried_options must be an ordered sequence of exact text pairs")
    pairs: list[tuple[str, str]] = []
    for pair in carried_options:
        if not isinstance(pair, Sequence) or isinstance(pair, (str, bytes)) or len(pair) != 2:
            raise GonolConstructionError("each carried option must be an exact text pair")
        key, value = pair
        key = _require_text(key, field="carried option key")
        value = _require_text(value, field="carried option value")
        if key.isspace():
            raise GonolConstructionError("carried option key must be exact non-empty text")
        if value.isspace():
            raise GonolConstructionError("carried option value must be exact non-empty text")
        pairs.append((key, value))
    return tuple(pairs)


def _has_suffix_coupling_options(carried_options: tuple[tuple[str, str], ...]) -> bool:
    return any(key.startswith("suffix-coupling.") for key, _value in carried_options)


def _relation_value(relation: str | None, *, options: ScaleOptionSet) -> str:
    if options.relation_policy == "declared-default":
        if options.default_relation is None:
            raise GonolConstructionError("declared-default relation policy requires a default relation")
        if relation is None:
            return options.default_relation
        relation_text = _require_text(relation, field="relation")
        if relation_text != options.default_relation:
            raise GonolConstructionError(
                f"{options.scale} scale relation must be declared default {options.default_relation!r}"
            )
        return relation_text
    if options.relation_policy == "caller-supplied-required":
        if options.default_relation is None:
            if relation is None:
                raise GonolConstructionError("relation must be exact caller-supplied text for this scale")
        elif relation is None:
            return options.default_relation
        relation_text = _require_text(relation, field="relation")
        if relation_text.isspace():
            raise GonolConstructionError("relation must be exact non-empty caller-supplied text")
        return relation_text
    if options.relation_policy == "caller-supplied-or-declared-default":
        if relation is None:
            if options.default_relation is None:
                raise GonolConstructionError("relation must be exact caller-supplied text for this scale")
            return options.default_relation
        relation_text = _require_text(relation, field="relation")
        if relation_text.isspace():
            raise GonolConstructionError("relation must be exact non-empty caller-supplied text")
        return relation_text
    raise GonolConstructionError(f"unknown relation policy: {options.relation_policy}")


def _json_payload(value: Any) -> Any:
    if isinstance(value, RuntimeMapping):
        return {str(key): _json_payload(item) for key, item in value.items()}
    if isinstance(value, tuple):
        return [_json_payload(item) for item in value]
    if isinstance(value, list):
        return [_json_payload(item) for item in value]
    return value


def _freeze_json(value: Any) -> Any:
    if isinstance(value, RuntimeMapping):
        return MappingProxyType({str(key): _freeze_json(item) for key, item in value.items()})
    if isinstance(value, tuple):
        return tuple(_freeze_json(item) for item in value)
    if isinstance(value, list):
        return tuple(_freeze_json(item) for item in value)
    return value


def _authority_value(authority: Any, name: str) -> Any:
    if isinstance(authority, RuntimeMapping):
        return authority.get(name)
    return getattr(authority, name, None)


def _authority_name(authority: Any) -> str:
    if isinstance(authority, RuntimeMapping):
        name = authority.get("authority_name") or authority.get("__name__")
        return str(name or "mapping")
    return str(getattr(authority, "__name__", authority.__class__.__name__))


def _public_gonol_sha256(carrier: tuple[str, ...]) -> str:
    payload = json.dumps(tuple(carrier), ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return sha256(payload).hexdigest()


def _geometry_observation(
    source_units: tuple[str, ...],
    *,
    geometry_authority: Any | None,
) -> Mapping[str, Any]:
    if geometry_authority is None:
        return _freeze_json(
            {
                "state": "hmmm",
                "authority": "ucns.public_gonol",
                "authority_binding": "not-supplied",
                "reason": "UCNS Public Gonol authority not supplied",
                "positions": (),
            }
        )

    carrier_value = _authority_value(geometry_authority, "PUBLIC_GONOL_157")
    if not isinstance(carrier_value, Sequence) or isinstance(carrier_value, (str, bytes)):
        raise GonolConstructionError("UCNS Public Gonol authority is missing PUBLIC_GONOL_157")
    carrier = tuple(carrier_value)
    if len(carrier) != 157:
        raise GonolConstructionError("UCNS Public Gonol carrier must contain exactly 157 positions")
    for index, glyph in enumerate(carrier):
        if not isinstance(glyph, str) or not glyph:
            raise GonolConstructionError("UCNS Public Gonol carrier entries must be non-empty strings")
        _require_text(glyph, field=f"UCNS Public Gonol carrier entry {index}")
    if len(set(carrier)) != len(carrier):
        raise GonolConstructionError("UCNS Public Gonol carrier entries must be unique")

    computed_digest = _public_gonol_sha256(carrier)
    declared_digest = str(_authority_value(geometry_authority, "PUBLIC_GONOL_SHA256") or "")
    if not declared_digest:
        digest_function = _authority_value(geometry_authority, "public_gonol_sha256")
        if callable(digest_function):
            declared_digest = str(digest_function())
    if declared_digest != computed_digest or computed_digest != PINNED_PUBLIC_GONOL_SHA256:
        raise GonolConstructionError(
            "UCNS Public Gonol digest mismatch: "
            f"constructor pins {PINNED_PUBLIC_GONOL_SHA256}, "
            f"declared {declared_digest or 'missing'}, computed {computed_digest}"
        )

    index_by_glyph = {glyph: index for index, glyph in enumerate(carrier)}
    supplied_position = _authority_value(geometry_authority, "public_gonol_position")
    if callable(supplied_position):
        for glyph, index in index_by_glyph.items():
            if supplied_position(glyph) != index:
                raise GonolConstructionError("UCNS public_gonol_position disagrees with PUBLIC_GONOL_157")
        positions = tuple(supplied_position(unit) for unit in source_units)
    else:
        positions = tuple(index_by_glyph.get(unit) for unit in source_units)

    return _freeze_json(
        {
            "state": "observed",
            "authority": "ucns.public_gonol",
            "authority_binding": "explicit",
            "authority_name": _authority_name(geometry_authority),
            "carrier_digest": computed_digest,
            "positions": positions,
        }
    )


def _validate_source_character_links(item: ClosedGonol) -> None:
    if item.scale == "character":
        if item.source_characters:
            raise GonolConstructionError("character gonols cannot carry nested source characters")
        return
    if len(item.source_characters) != len(item.source_units):
        raise GonolConstructionError("source character gonol count does not match source units")
    for index, (unit, character) in enumerate(zip(item.source_units, item.source_characters, strict=True)):
        if character.scale != "character":
            raise GonolConstructionError("source characters must be closed character gonols")
        if character.source_units != (unit,):
            raise GonolConstructionError("source character gonol does not match source unit")
        if character.occurrence != index:
            raise GonolConstructionError("source character occurrence does not preserve source order")
        if character.participants or character.source_characters:
            raise GonolConstructionError("source character gonols must remain atomic leaves")


def _validate_closed_gonol(item: ClosedGonol) -> None:
    seen, visiting = set(), set()
    pending = [(item, False)]
    while pending:
        node, ready = pending.pop()
        if not isinstance(node, ClosedGonol):
            raise GonolConstructionError("native closure required")
        key = id(node)
        if key in seen:
            continue
        if not ready:
            if key in visiting:
                raise GonolConstructionError("cyclic participants")
            visiting.add(key)
            pending.append((node, True))
            pending.extend((p, False) for p in (*node.source_characters, *node.participants))
            continue
        visiting.remove(key)
        options = _option_set(node.scale)
        if node.option_set_id != options.option_set_id or _relation_value(node.relation, options=options) != node.relation:
            raise GonolConstructionError("invalid closure profile")
        _require_text(node.source_id, field="source_id")
        _validate_source_character_links(node)
        _check_scale(options, node.source_units, node.participants, node.carried_options, node.occurrence)
        if node.source_units != tuple("".join(node.source_units)):
            raise GonolConstructionError("individual scalar units required")
        expected = _frame(node.source_units, node.participants)
        if (node.frame.rays != expected.rays or node.frame.radius != expected.radius or
                len(node.frame.participants) != len(expected.participants)):
            raise GonolConstructionError("local geometry differs")
        for actual, wanted in zip(node.frame.participants, expected.participants):
            if hasattr(wanted, "interior"):
                if not hasattr(actual, "interior") or actual.direction != wanted.direction:
                    raise GonolConstructionError("missing child frame")
                if actual.interior is not wanted.interior and h.closed_record(actual.interior) != h.closed_record(wanted.interior):
                    raise GonolConstructionError("foreign child frame")
            elif actual != wanted:
                raise GonolConstructionError("foreign scalar")
        seen.add(key)


def _close_validated_gonol(
    *,
    options: ScaleOptionSet,
    source_id: str,
    units: tuple[str, ...],
    source_characters: tuple[ClosedGonol, ...],
    closed: tuple[ClosedGonol, ...],
    carried: tuple[tuple[str, str], ...],
    relation_value: str,
    occurrence: int,
    geometry_authority: Any | None,
) -> ClosedGonol:
    if geometry_authority is not None:
        _geometry_observation(units, geometry_authority=geometry_authority)
    return ClosedGonol(occurrence, options.scale, options.option_set_id, relation_value,
                       source_id, units, source_characters, closed, carried, _frame(units, closed))


def _source_character_gonols(
    *,
    source_id: str,
    units: tuple[str, ...],
    geometry_authority: Any | None,
) -> tuple[ClosedGonol, ...]:
    if not units:
        return ()
    options = _option_set("character")
    relation_value = _relation_value(None, options=options)
    characters: list[ClosedGonol] = []
    for index, unit in enumerate(units):
        character = _close_validated_gonol(
            options=options,
            source_id=f"{source_id}#source-character:{index}",
            units=(unit,),
            source_characters=(),
            closed=(),
            carried=(),
            relation_value=relation_value,
            occurrence=index,
            geometry_authority=geometry_authority,
        )
        characters.append(character)
    return tuple(characters)


def construct_gonol(
    *,
    scale: str,
    source_id: str,
    source: str | None = None,
    participants: Sequence[ClosedGonol] | None = None,
    relation: str | None = None,
    carried_options: Sequence[Sequence[str]] | None = None,
    geometry_authority: Any | None = None,
    occurrence: int = 0,
) -> ClosedGonol:
    """Close one gonol at a declared scale using its option set."""

    options = _option_set(scale)
    source_id = _require_text(source_id, field="source_id")
    if isinstance(occurrence, bool) or not isinstance(occurrence, int) or occurrence < 0:
        raise GonolConstructionError("occurrence must be a non-negative integer")
    units = _source_units(source, options=options)
    closed = _closed_participants(participants)
    carried = _carried_option_pairs(carried_options)
    _check_scale(options, units, closed, carried, occurrence)
    relation_value = _relation_value(relation, options=options)
    source_characters = (
        ()
        if options.scale == "character"
        else _source_character_gonols(
            source_id=source_id,
            units=units,
            geometry_authority=geometry_authority,
        )
    )
    return _close_validated_gonol(
        options=options,
        source_id=source_id,
        units=units,
        source_characters=source_characters,
        closed=closed,
        carried=carried,
        relation_value=relation_value,
        occurrence=occurrence,
        geometry_authority=geometry_authority,
    )



def _check_scale(options, units, closed, carried, occurrence):
    if type(occurrence) is not int or occurrence < 0:
        raise GonolConstructionError("invalid occurrence")
    if options.scale == "character" and len(units) != 1:
        raise GonolConstructionError("single character required")
    _carried_option_pairs(carried)
    if options.scale == "character" and closed:
        raise GonolConstructionError("character scale does not accept closed participants")
    if options.scale == "character" and carried:
        raise GonolConstructionError("character scale does not carry declared options")
    if options.scale != "suffix" and _has_suffix_coupling_options(carried):
        raise GonolConstructionError("suffix-coupling options must be carried by a closed suffix gonol")
    if options.scale == "suffix" and closed:
        raise GonolConstructionError("suffix scale does not accept closed participants")
    if options.scale == "suffix-coupling":
        if len(closed) != 2 or closed[1].scale != "suffix":
            raise GonolConstructionError(
                "suffix-coupling scale requires ordered closed base and closed suffix participants"
            )
        if carried:
            raise GonolConstructionError(
                "suffix-coupling options must be carried by the closed suffix participant"
            )
    if not units and not closed:
        raise GonolConstructionError("construction requires source evidence or closed participants")
    if options.scale == "recursive" and len(closed) < 2:
        raise GonolConstructionError("recursive scale requires at least two closed participants")
