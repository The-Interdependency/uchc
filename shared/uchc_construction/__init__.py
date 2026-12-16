# ratios: loc_comments=189:18 imports_exports=8:7 calls_definitions=87:28
# SPDX-License-Identifier: MPL-2.0
"""Construct and replay language-scoped physical input from UCHC scalar slots."""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from hashlib import sha256
from importlib import import_module
from pathlib import Path
import json

from uchc_halving import (PROFILE, closed_record, construct_glyph, construct_sequence,
                          construct_text, replay_closed)

# These eight language identities were qualified together in Stack.
SUPPORTED_LANGUAGES = ("c", "cpp", "fortran", "java", "python", "ruby", "rust", "typescript")

__all__ = (
    "SUPPORTED_LANGUAGES", "LanguageVoid", "LanguageGlyph", "PhysicalPage",
    "recover_glyph", "spelling_slots", "recover_spelling_slots",
    "LANGUAGE_SOURCE", "SLOT_SOURCE", "SPELLING_SOURCE",
)


# Historical source strings participate in the native receipts.
LANGUAGE_SOURCE = "stack:grammar-inventory:language"
SLOT_SOURCE = "stack:grammar-inventory:language-scalar"
SPELLING_SOURCE = "stack:grammar-inventory:spelling-slots"


@lru_cache(maxsize=1)
def _unicode():
    # These two owner modules comprise the Unicode frame's geometry at UCNS
    # 835f889c49df9ad467a80517fab03e8ea272ffb5.
    hashes = {
        "scalar_bearing": "e2f31f51676974b1d40379c7ff211926c86d9d6a9f37bd8c36c14dff17215013",
        "unicode_gonol": "5360325a51418835f6a4a3c037253ed79b35b2820073cf080ccda9d52cff0c5c",
    }
    for name, expected in hashes.items():
        module = import_module("ucns." + name)
        if sha256(Path(module.__file__).read_bytes()).hexdigest() != expected:
            raise ValueError(f"UCNS_UNICODE_SOURCE_DRIFT: {name}")
    return import_module("ucns.unicode_gonol")


@lru_cache(maxsize=len(SUPPORTED_LANGUAGES))
def _language_identity(language, native):
    return construct_text(language, source=LANGUAGE_SOURCE, ucns_source_root=native)


@lru_cache(maxsize=1024)
def _slot_identity(language, char, native):
    return construct_sequence(
        (_language_identity(language, native), construct_glyph(char, ucns_source_root=native)),
        source=SLOT_SOURCE, ucns_source_root=native,
    )


def _replay(record):
    try:
        return replay_closed(record)
    except (AttributeError, IndexError, KeyError, TypeError) as error:
        raise ValueError("INVALID_CLOSED_GRAPH") from error


def _same(left, right):
    return (json.dumps(left, sort_keys=True, allow_nan=False)
            == json.dumps(right, sort_keys=True, allow_nan=False))


@dataclass(frozen=True)
class LanguageGlyph:
    language: str
    placement: object
    identity: object

    def record(self):
        glyph = self.placement.glyph
        return {
            "language": self.language,
            "identity": closed_record(self.identity),
            "glyph": glyph.record(),
            "placement": self.placement.record(),
        }


@dataclass(frozen=True)
class LanguageVoid:
    """Total scalar address space. Looking up a slot never enters it on a page."""
    language: str

    def __post_init__(self):
        if self.language not in SUPPORTED_LANGUAGES:
            raise ValueError(f"UNSUPPORTED_LANGUAGE: {self.language}")

    def __len__(self):
        return 0x110000 - (0xE000 - 0xD800)

    def __iter__(self):
        for start, stop in ((0, 0xD800), (0xE000, 0x110000)):
            yield from map(chr, range(start, stop))

    def __getitem__(self, char):
        if not isinstance(char, str) or len(char) != 1:
            raise ValueError("ONE_UNICODE_SCALAR_REQUIRED")
        return _slot(self.language, char)

    def describe(self, char):
        return self[char].record()

    @property
    def source(self):
        return "stack:grammar-inventory:physical/" + self.language

    def page(self, text=""):
        if not isinstance(text, str):
            raise TypeError("UNICODE_TEXT_REQUIRED")
        return self._selected_page(tuple(self[char].identity for char in text))

    def _selected_page(self, slots):
        if not slots:
            return PhysicalPage(self, None, None)
        # Project the physical text from the selected slots. On this separate
        # scale UCHC uses the native scalar bearing for each entered character.
        text = "".join(slot.participants[1].identity for slot in slots)
        physical = construct_text(text, source=self.source)
        selected = construct_sequence(slots, source=self.source + "/selected",
                                      bearing="exit-heading-v1")
        return PhysicalPage(self, physical, selected)

    def replay(self, record):
        if (not isinstance(record, dict) or set(record) != {"language", "closed"}
                or record["language"] != self.language):
            raise ValueError("PAGE_LANGUAGE_OR_FORMAT_MISMATCH")
        if record["closed"] is None:
            return self.page()
        root = _replay(record["closed"])
        if (root.relation != PROFILE + ":sequence" or len(root.participants) != 2
                or any(not hasattr(child, "interior") for child in root.participants)):
            raise ValueError("PHYSICAL_PAGE_PAIR_REQUIRED")
        physical, selected = (child.interior for child in root.participants)
        if physical.relation != PROFILE + ":text" or selected.relation != PROFILE + ":sequence":
            raise ValueError("PHYSICAL_TEXT_AND_SLOT_SEQUENCE_REQUIRED")
        page = self.page("".join(physical.recover()))
        # Compare the complete graph: order, each slot's language and scalar,
        # both projections, their bearings, and the exact native vector records.
        if not _same(page.record()["closed"]["graph"], record["closed"]["graph"]):
            raise ValueError("PAGE_GEOMETRY_MISMATCH")
        return page


@lru_cache(maxsize=512)
def _slot(language, char):
    placement, = _unicode().build_unicode_scalar_frame(char).placements
    # This closure identifies the pair. The potential physical placement
    # remains at unit radius until an occurrence is entered on a page.
    return LanguageGlyph(language, placement, _slot_identity(language, char, None))


def spelling_slots(language, text, *, ucns_source_root=None):
    """Ordered language/scalar identities of a spelling. No physical input event."""
    LanguageVoid(language)
    if not isinstance(text, str):
        raise TypeError("UNICODE_TEXT_REQUIRED")
    if not text:
        return None
    return _spelling(language, text, ucns_source_root)


@lru_cache(maxsize=1024)
def _spelling(language, text, native):
    slots = tuple(_slot_identity(language, char, native) for char in text)
    return construct_sequence(slots, source=SPELLING_SOURCE, bearing="exit-heading-v1",
                              ucns_source_root=native)


def _read_slot(node, native):
    if (getattr(node, "relation", None) != PROFILE + ":sequence"
            or len(node.participants) != 2):
        raise ValueError("LANGUAGE_SCALAR_IDENTITY_REQUIRED")
    name, scalar = node.participants
    if (not hasattr(name, "interior") or name.interior.relation != PROFILE + ":text"
            or not hasattr(scalar, "identity")):
        raise ValueError("LANGUAGE_SCALAR_PARTICIPANTS_REQUIRED")
    language, char = "".join(name.interior.recover()), scalar.identity
    LanguageVoid(language)
    if (node.projection != _slot_identity(language, char, native).projection
            or node.source != SLOT_SOURCE or name.interior.source != LANGUAGE_SOURCE
            or name.bearing != "root-endpoint-v1" or name.interior.radius != 1
            or any(not hasattr(p, "turn") for p in name.interior.participants)):
        raise ValueError("LANGUAGE_SCALAR_IDENTITY_MISMATCH")
    return language, char


def recover_spelling_slots(language, node, *, ucns_source_root=None):
    """Read each pair from the verified native interior, and check order and profile."""
    LanguageVoid(language)
    if node is None:
        return ""
    if getattr(node, "relation", None) != PROFILE + ":sequence":
        raise ValueError("LANGUAGE_SPELLING_SLOTS_REQUIRED")
    characters = []
    for selected in node.participants:
        slot_language, char = _read_slot(getattr(selected, "interior", None), ucns_source_root)
        if slot_language != language:
            raise ValueError("FOREIGN_LANGUAGE_SLOT")
        characters.append(char)
    text = "".join(characters)
    if (node.source != SPELLING_SOURCE or node.radius != 1
            or any(p.bearing != "exit-heading-v1" for p in node.participants)):
        raise ValueError("LANGUAGE_SPELLING_SLOT_FRAME_MISMATCH")
    return text


def recover_glyph(record):
    """Recover both participants from the identity graph; verify the displayed placement."""
    if not isinstance(record, dict) or "identity" not in record:
        raise ValueError("GLYPH_IDENTITY_REQUIRED")
    graph = _replay(record["identity"])
    language, char = _read_slot(graph, None)
    recovered = LanguageVoid(language)[char]
    expected = recovered.record()
    # Replay already validated vectors under their own historical authority.
    if (not _same(expected["identity"]["graph"], record["identity"]["graph"])
            or not _same(expected, dict(record, identity=expected["identity"]))):
        raise ValueError("LANGUAGE_SCALAR_RECORD_MISMATCH")
    return recovered


@dataclass(frozen=True)
class PhysicalPage:
    void: LanguageVoid
    graph: object
    selected: object

    @property
    def text(self):
        return "".join(self.graph.recover()) if self.graph is not None else ""

    @property
    def word_start(self):
        """Physical scalar offset following the last deliberate U+0020."""
        return self.text.rfind(" ") + 1

    def enter(self, char):
        prior = tuple(p.interior for p in self.selected.participants) if self.selected else ()
        return self.void._selected_page((*prior, self.void[char].identity))

    def record(self):
        root = None
        if self.graph is not None:
            root = construct_sequence((self.graph, self.selected), bearing="exit-heading-v1",
                                      source=self.void.source + "/page")
        return {"language": self.void.language,
                "closed": closed_record(root) if root is not None else None}
# ratios: loc_comments=189:18 imports_exports=8:7 calls_definitions=87:28
