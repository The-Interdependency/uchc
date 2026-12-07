"""Installed, preconstructed language parts and independent native replay controls."""
from copy import deepcopy
import json
from unittest.mock import patch

import pytest

from uchc_construction import SUPPORTED_LANGUAGES, spelling_slots
from uchc_construction.parts import language_parts
from uchc_halving import closed_record, replay_closed


def test_original_python_def_packet_survives_without_constructing_text():
    part = language_parts("python").lookup("def")
    assert part.root == "6a1503b10eec49e0c0867757b1f21e8457c8ce4cdb759e973a4282653aecb4fd"
    original = closed_record(spelling_slots("python", "def"))
    with patch("uchc_construction.spelling_slots", side_effect=AssertionError("reconstructed")), \
         patch("uchc_halving.construct_text", side_effect=AssertionError("reconstructed")):
        assert part.record() == original
        assert part.construct().receipt == part.root
    assert any(use["address"] == "python/rules/function_definition/members/1" for use in part.uses)
    assert len({use["address"] for use in part.uses}) >= 2


@pytest.mark.parametrize("language", SUPPORTED_LANGUAGES)
def test_every_installed_spelling_is_indexed_and_replays(language):
    catalog = language_parts(language)
    assert catalog.language == language and len(catalog) > 0
    spellings = set()
    for part in catalog:
        assert part.language == language
        assert part.spelling and part.spelling not in spellings
        assert catalog.lookup(part.spelling) is part
        assert part.uses
        spellings.add(part.spelling)
        frame = part.construct()
        # The archive replays the language-specific slot at every occurrence.
        assert len(frame.participants) == len(part.spelling)
        assert frame.receipt == spelling_slots(language, part.spelling).receipt
    assert all(isinstance(family, dict) for family in catalog.families)
    assert all(isinstance(external, dict) for external in catalog.externals)


def test_repeated_surface_and_false_graph_failures():
    cpp = language_parts("cpp").lookup("++")
    assert cpp.root != language_parts("c").lookup("++").root
    assert len({row["address"] for row in cpp.uses}) >= 2
    native = cpp.construct()
    assert native.participants[0].interior is native.participants[1].interior
    packet = cpp.record()
    packet["vectors"]["placement_endpoint"] = []
    with pytest.raises(ValueError):
        replay_closed(packet)
    assert cpp.record()["vectors"]["placement_endpoint"]
    original = cpp.uses
    changed = deepcopy(original)
    changed[0]["address"] = "unrelated"
    assert cpp.uses == original


def test_lookup_refuses_undeclared_and_precedence_labels():
    ts = language_parts("typescript")
    for spelling in ("binary_plus", "some user defined identifier", "\x00"):
        with pytest.raises(KeyError):
            ts.lookup(spelling)
    with pytest.raises(ValueError, match="UNSUPPORTED_LANGUAGE"):
        language_parts("tsx")


@pytest.mark.parametrize("language", SUPPORTED_LANGUAGES)
def test_every_declaration_reopens_with_its_source_semantics(language):
    catalog = language_parts(language)
    declarations = catalog.declarations
    assert len(declarations) == len(catalog.families) + len(catalog.externals)
    assert len({item.root for item in declarations}) == len(declarations)
    assert set(item.root for item in declarations).isdisjoint(part.root for part in catalog)
    for item in declarations:
        assert item.construct().receipt == item.root


def test_python_scanner_state_has_a_record_without_a_typed_spelling():
    python = language_parts("python")
    indent, = [item for item in python.declarations if item.definition.get("name") == "_indent"]
    assert indent.kind == "SYMBOL"
    assert indent.construct().receipt == indent.root
    with pytest.raises(KeyError):
        python.lookup("_indent")


def test_cli_emits_native_packet_and_enumerates_spellings(monkeypatch, capsys):
    from uchc_construction.parts import main
    import sys
    monkeypatch.setattr(sys, "argv", ["parts", "python", "def", "--record"])
    main()
    assert json.loads(capsys.readouterr().out) == language_parts("python").lookup("def").record()
    monkeypatch.setattr(sys, "argv", ["parts", "python"])
    main()
    assert json.loads(capsys.readouterr().out) == [part.spelling for part in language_parts("python")]


def test_graph_pool_digest_refuses_one_changed_byte(monkeypatch):
    from uchc_construction import parts
    data = parts._read("graphs", "python.json")
    monkeypatch.setattr(parts, "_read", lambda *path: data + b" " if path == ("graphs", "python.json") else data)
    with pytest.raises(ValueError, match="catalog digest"):
        parts._resource("python", "graphs")


def test_contexts_scanner_families_and_lexical_boundaries():
    assert any(use["kind"] == "source-witness"
               for use in language_parts("c").lookup("*/").uses)
    assert language_parts("ruby").lookup("%w(").uses
    fortran = language_parts("fortran")
    family, = [family for family in fortran.families
               if family.get("representative") == "program"
               and len(family.get("choices", [])) == len("program")]
    assert all(char in choices for char, choices in zip("PrOgRaM", family["choices"], strict=True))
    # User-entered variants remain structurally constructible independent of enumeration.
    declaration, = [item for item in fortran.declarations if item.definition == family]
    assert declaration.construct_member("PrOgRaM").receipt == spelling_slots("fortran", "PrOgRaM").receipt
    assert declaration.construct_member("PrOgRaM").receipt != fortran.lookup("program").root
    with pytest.raises(ValueError, match="outside"):
        declaration.construct_member("P0oGrAm")
    with pytest.raises(ValueError, match="no exact"):
        next(item for item in fortran.declarations if item.kind == "SYMBOL").construct_member("name")


@pytest.mark.parametrize("language", SUPPORTED_LANGUAGES)
def test_glyphs_are_exactly_the_archived_spelling_participants(language):
    catalog = language_parts(language)
    glyphs = {glyph.character: glyph for glyph in catalog.glyphs}
    assert set(glyphs) == {char for part in catalog for char in part.spelling}
    for char, glyph in glyphs.items():
        assert glyph.root == catalog.glyph(char).construct().identity.receipt


def test_symbol_alias_and_physical_source_are_independently_qualified():
    c = language_parts("c")
    assert c.lookup("#include").construct().participants[0].interior.receipt == c.glyph("#").root
    fortran = language_parts("fortran")
    aliases = {item["display_name"] for item in fortran.aliases}
    for name in ("label", "statement_label", "statement_label_reference"):
        assert name in aliases
        with pytest.raises(KeyError):
            fortran.lookup(name)
