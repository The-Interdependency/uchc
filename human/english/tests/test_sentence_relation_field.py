# SPDX-License-Identifier: FSL-1.1-ALv2
# Copyright 2026 Erin Spencer
"""Verify that sentence-role recovery respects admission and native field replay."""

import json

import pytest

from english_gonol.language.source import LexemeRecord, SenseRecord, SynsetRecord, WordnetSnapshot
from english_gonol.sentence_relations import construct, from_structural, replay
from english_gonol.structural_construct import build
from english_gonol.structural_query import StructuralField


GATE = "The gate between the fields is open."
MARKED = "The open gate between the fields has a boundary marked by a red frame."


@pytest.fixture(scope="module")
def field(tmp_path_factory):
    # Alphabetical vocabulary admits the words without encoding the sample clauses.
    words = "The a between boundary by fields frame gate has is marked open red the."
    snapshot = WordnetSnapshot(
        lexemes=(LexemeRecord("sample", "n", (), (SenseRecord("s1", "n1", ()),)),),
        synsets=(SynsetRecord("n1", "n", ("sample",), (words,), ()),),
        source_tree_sha256="0" * 64, source_file_count=1,
    )
    folder = tmp_path_factory.mktemp("sentence-field") / "field"
    build(snapshot, out_dir=folder, public_position=lambda scalar: None,
          producer={"standing": "fixture-only"})
    with StructuralField(folder) as opened:
        yield opened


@pytest.mark.parametrize("text", (GATE, MARKED))
def test_verified_and_raw_readings_agree(field, text):
    query = field.construct(text)
    original = json.loads(json.dumps(query))
    record = from_structural(field, query)
    assert query == original
    assert field.compose(query, relation="sentence")["standing"] == "logically-closed"
    assert record["standing"] == "recognized"
    assert record["state"]["text"] == "open"
    assert ("own_boundary" in record["unresolved"]) == (text == GATE)
    assert record["structural_input"]["receipt_sha256"] == original["receipt_sha256"]
    assert {k: v for k, v in record.items() if k != "structural_input"} == construct(text)
    assert construct(text, field=field) == record
    assert replay(json.loads(json.dumps(record)), field=field) == record


def test_verified_reading_rejects_receipt_or_graph_tampering(field):
    query = field.construct(GATE)
    record = from_structural(field, query)
    with pytest.raises(ValueError):
        replay(record)
    record["structural_input"]["receipt_sha256"] = "0" * 64
    with pytest.raises(ValueError):
        replay(record, field=field)
    query["parts"][0]["start"] += 1
    with pytest.raises(ValueError):
        from_structural(field, query)


def test_unadmitted_subject_cannot_receive_roles_from_field(field):
    text = "The path between the fields is open."
    assert construct(text)["standing"] == "recognized"
    record = construct(text, field=field)
    assert record["standing"] == "unsupported"
    assert record["reason"] == "participant-admission-required"
    for key in ("subject", "state", "between", "separates", "own_boundary"):
        assert record[key] is None
    assert replay(record, field=field) == record
