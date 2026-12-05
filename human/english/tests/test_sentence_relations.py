# SPDX-License-Identifier: FSL-1.1-ALv2
# Copyright 2026 Erin Spencer
"""Public behavioral checks for source-grounded English state and boundary roles."""

import json
import os
import subprocess
import sys

import pytest

from english_gonol.sentence_relations import construct, replay


BASELINE = "The gate between the fields is open."
MARKED = "The open gate between the fields has a boundary marked by a red frame."


def assert_mention(source, mention, *spellings):
    assert mention is not None
    assert 0 <= mention["start"] < mention["end"] <= len(source)
    assert source[mention["start"]:mention["end"]] == mention["text"]
    assert mention["text"] in spellings


@pytest.mark.parametrize(
    ("source", "subject", "location", "state"),
    [
        (BASELINE, "gate", "fields", "open"),
        ("The gate between the fields is closed.", "gate", "fields", "closed"),
        ("The path between the fields is open.", "path", "fields", "open"),
        ("The shop between the buildings is open.", "shop", "buildings", "open"),
    ],
)
def test_copula_attaches_to_the_subject_and_leaves_its_extent_open(source, subject, location, state):
    record = construct(source)
    assert record["standing"] == "recognized"
    assert record["source"] == source
    assert_mention(source, record["subject"], subject, "The " + subject)
    assert_mention(source, record["state"], state)
    assert_mention(source, record["between"], location, "the " + location)
    assert record["separates"] is None
    assert record["own_boundary"] is None
    assert "own_boundary" in record["unresolved"]


def test_explicit_separation_does_not_supply_position_state_or_extent():
    source = "The gate separates the fields."
    record = construct(source)
    assert record["standing"] == "recognized"
    assert_mention(source, record["subject"], "gate", "The gate")
    assert_mention(source, record["separates"], "fields", "the fields")
    assert record["between"] is None
    assert record["state"] is None
    assert record["own_boundary"] is None
    assert "own_boundary" in record["unresolved"]


@pytest.mark.parametrize(
    ("source", "relation", "targets"),
    [
        (MARKED, "marked-by", ("red frame", "a red frame")),
        (
            "The gate between the fields is open, and its boundary is marked by the red frame.",
            "marked-by",
            ("red frame", "the red frame"),
        ),
        (
            "The gate between the fields is open, and its own boundary is the iron rim.",
            "is",
            ("iron rim", "the iron rim"),
        ),
    ],
)
def test_boundary_marker_and_boundary_identity_preserve_their_different_relations(source, relation, targets):
    record = construct(source)
    assert record["standing"] == "recognized"
    assert_mention(source, record["state"], "open")
    assert_mention(source, record["between"], "fields", "the fields")
    assert record["separates"] is None
    boundary = record["own_boundary"]
    assert boundary["relation"] == relation
    assert_mention(source, boundary["target"], *targets)
    assert "own_boundary" not in record["unresolved"]


def test_mentioning_frames_as_a_location_does_not_make_them_the_subjects_extent():
    source = "The gate between the frames is open."
    record = construct(source)
    assert record["standing"] == "recognized"
    assert_mention(source, record["between"], "frames", "the frames")
    assert_mention(source, record["state"], "open")
    assert record["own_boundary"] is None
    assert "own_boundary" in record["unresolved"]


@pytest.mark.parametrize(("subject", "neighbor"), [("latch", "gate"), ("gate", "latch")])
def test_swapping_subject_and_nearby_noun_swaps_state_owner(subject, neighbor):
    source = f"The {subject} near the {neighbor} is open."
    record = construct(source)
    assert record["standing"] == "recognized"
    assert_mention(source, record["subject"], subject, "The " + subject)
    assert_mention(source, record["state"], "open")
    assert record["between"] is None
    assert record["own_boundary"] is None


@pytest.mark.parametrize(
    ("neighbor", "gate_owns_boundary"),
    [("the two fields", True), ("a latch", False), ("the pair", False)],
)
def test_nearby_noun_number_constrains_boundary_ownership(neighbor, gate_owns_boundary):
    source = f"The gate near {neighbor} is open, and its own boundary is the rim."
    record = construct(source)
    assert record["standing"] == "recognized"
    assert_mention(source, record["subject"], "gate")
    assert_mention(source, record["state"], "open")
    assert record["between"] is None
    if gate_owns_boundary:
        assert record["own_boundary"]["relation"] == "is"
        assert_mention(source, record["own_boundary"]["target"], "the rim")
    else:
        assert record["own_boundary"] is None
    assert ("own_boundary" in record["unresolved"]) != gate_owns_boundary


@pytest.mark.parametrize(
    ("neighbor", "frames_own_boundary"),
    [("a gate", True), ("two frames", False), ("a guard", False)],
)
def test_plural_boundary_owner_beside_an_explicitly_numbered_neighbor(neighbor, frames_own_boundary):
    source = f"The two frames near {neighbor} are open, and their own boundary is the rim."
    record = construct(source)
    assert record["standing"] == "recognized"
    assert_mention(source, record["subject"], "frames")
    assert_mention(source, record["state"], "open")
    if frames_own_boundary:
        assert record["own_boundary"]["relation"] == "is"
        assert_mention(source, record["own_boundary"]["target"], "the rim")
    else:
        assert record["own_boundary"] is None
    assert ("own_boundary" in record["unresolved"]) != frames_own_boundary


def test_a_frame_marking_the_fields_boundary_belongs_to_the_fields():
    source = "The fields near the gate have a boundary marked by a red frame."
    record = construct(source)
    assert record["standing"] == "recognized"
    assert_mention(source, record["subject"], "fields", "The fields")
    assert record["own_boundary"]["relation"] == "marked-by"
    assert_mention(source, record["own_boundary"]["target"], "red frame", "a red frame")
    assert record["separates"] is None


def test_a_competing_singular_antecedent_leaves_the_gates_own_boundary_unresolved():
    source = "The gate between the pair is open, and its own boundary is the rim."
    record = construct(source)
    assert record["own_boundary"] is None
    assert "own_boundary" in record["unresolved"]


@pytest.mark.parametrize(
    "source",
    [
        "The gate between the fields is not open.",
        "Is the gate between the fields open?",
        'A sign reads "The gate between the fields is open."',
        "If the gate between the fields is open, the path is closed.",
        "Does the shop separate the buildings?",
    ],
)
def test_unasserted_and_unsupported_clauses_produce_no_affirmative_reading(source):
    record = construct(source)
    assert record["standing"] == "unsupported"
    assert record["source"] == source
    for role in ("subject", "state", "between", "own_boundary", "separates"):
        assert record[role] is None


def test_replay_checks_the_source_binding_even_for_well_formed_mentions():
    record = construct(MARKED)
    wire = json.loads(json.dumps(record))
    replay(wire)
    wire["state"] = wire["between"]
    with pytest.raises(ValueError):
        replay(wire)


def test_module_cli_emits_the_public_record():
    result = subprocess.run(
        [sys.executable, "-m", "english_gonol", "--relations", BASELINE],
        check=True, capture_output=True, text=True,
        env={**os.environ, "PYTHONPATH": os.pathsep.join(sys.path)},
    )
    assert json.loads(result.stdout) == construct(BASELINE)
