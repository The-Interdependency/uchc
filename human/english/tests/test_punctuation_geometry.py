"""Acceptance checks on replayed native discs. All expectations come from the text."""
from fractions import Fraction
import json
import os

import pytest

from english_gonol.punctuation import construct_punctuation, main, parse_punctuation, replay_punctuation
from uchc_halving import closed_record, construct_text, replay_closed


NATIVE = {"ucns_source_root": os.environ.get("ENGLISH_PUNCTUATION_UCNS_ROOT")}


def build(source):
    result = construct_punctuation(source, **NATIVE)
    root = replay_closed(result["geometry"]["closed"], **NATIVE)
    assert "".join(root.recover()) == source
    return root


def children(node):
    return [part.interior for part in node.participants]


def surfaces(node):
    return ["".join(child.recover()) for child in children(node)]


def child(node, source):
    return children(node)[surfaces(node).index(source)]


def test_comma_moves_same_words_between_native_frames():
    plain = build("Let's eat Grandma!")
    addressed = build("Let's eat, Grandma!")
    object_frame = child(child(plain, "Let's eat Grandma"), "eat Grandma")
    assert surfaces(object_frame) == ["eat", " ", "Grandma"]
    speech = child(addressed, "Let's eat, Grandma")
    assert surfaces(speech) == ["Let's eat", ",", " ", "Grandma"]
    command = child(speech, "Let's eat")
    assert surfaces(command)[-1] == "eat"
    # The verb's actual local ray moves from 1/8 to 1/2. Its closed interior is identical.
    assert object_frame.rays[0].radius == Fraction(1, 8)
    assert command.rays[-1].radius == Fraction(1, 2)
    assert child(object_frame, "eat").receipt == child(command, "eat").receipt
    assert plain.endpoint.record() != addressed.endpoint.record()


def test_naming_and_medial_address_attach_to_different_participants():
    naming = child(build("Call me Jo."), "Call me Jo")
    assert surfaces(naming) == ["Call", " ", "me Jo"]
    assert surfaces(child(naming, "me Jo")) == ["me", " ", "Jo"]
    address = child(build("Call me, Jo."), "Call me, Jo")
    assert surfaces(address) == ["Call me", ",", " ", "Jo"]
    medial = child(build("Call, Jo, now."), "Call, Jo, now")
    assert surfaces(medial) == ["Call", ", Jo,", " ", "now"]
    assert surfaces(child(medial, ", Jo,")) == [",", " ", "Jo", ","]


def test_nested_scope_returns_to_its_host_and_repeated_turns_stay_separate():
    text = 'She said, “Stop (here [now])!”'
    turns = build(text + "\r\n" + text)
    assert surfaces(turns) == [text, "\r", "\n", text]
    for turn in children(turns)[::3]:
        quote = '“Stop (here [now])!”'
        assert surfaces(turn) == ["She said", ",", " ", quote]
        utterance = child(child(turn, quote), quote[1:-1])
        assert surfaces(utterance) == ["Stop (here [now])", "!"]
        aside = child(child(utterance, "Stop (here [now])"), "(here [now])")
        assert surfaces(aside) == ["(", "here [now]", ")"]
        assert surfaces(child(child(aside, "here [now]"), "[now]")) == ["[", "now", "]"]


def test_series_clauses_and_quantities_close_at_their_own_scale():
    command = child(build("Bring tea, milk and honey."), "Bring tea, milk and honey")
    assert surfaces(child(command, "tea, milk and honey")) == ["tea", ",", " ", "milk", " ", "and", " ", "honey"]
    clauses = build("I ran; you sat; we ate.")
    assert surfaces(clauses) == ["I ran", ";", " ", "you sat", ";", " ", "we ate."]
    assert surfaces(child(clauses, "we ate.")) == ["we ate", "."]
    body = child(build("Marley was dead: to begin with."), "Marley was dead: to begin with")
    assert surfaces(body) == ["Marley was dead", ":", " ", "to begin with"]
    clause = child(build("Meet at 12:30 with 3.14."), "Meet at 12:30 with 3.14")
    assert surfaces(child(clause, "12:30")) == ["12", ":", "30"]
    assert surfaces(child(clause, "3.14")) == ["3", ".", "14"]


def test_local_marks_retain_their_operands_and_terminal_scope():
    host = child(build("The well-lit sign—he said—fell."), "The well-lit sign—he said—fell")
    assert surfaces(child(host, "well-lit")) == ["well", "-", "lit"]
    assert surfaces(child(host, "—he said—")) == ["—", "he said", "—"]
    for mark in ".?!":
        clause = build("Go" + mark)
        assert surfaces(clause) == ["Go", mark]
    turn = build('He said, “Wait—”')
    assert surfaces(child(child(turn, "“Wait—”"), "Wait—")) == ["Wait", "—"]
    record = construct_punctuation("That, I should think, becomes obvious; don’t you?", **NATIVE)
    tree = replay_closed(record["geometry"]["closed"], **NATIVE)
    assert surfaces(tree) == ["That, I should think, becomes obvious", ";", " ", "don’t you?"]
    assert surfaces(child(tree, "don’t you?")) == ["don’t you", "?"]
    assert any(item.get("rule") == "ellipsis.question" for item in record["geometry"]["hmmm"])


def test_uncertain_marks_preserve_source_without_a_guessed_attachment():
    for raw, parts in [("One, two", ["One", ",", " ", "two"]), ("a/b", ["a", "/", "b"]),
                       ("cat’s", ["cat’s"]), ("(open", ["(", "open"])]:
        record = construct_punctuation(raw, **NATIVE)
        assert record["geometry"]["hmmm"]
        assert surfaces(replay_closed(record["geometry"]["closed"], **NATIVE)) == parts
    assert construct_punctuation("", **NATIVE)["geometry"]["closed"] is None
    source = "One: two: three."
    record = construct_punctuation(source, **NATIVE)
    assert {"crossing": [[0, 8], [5, 15]]} in record["geometry"]["hmmm"]
    assert "".join(replay_closed(record["geometry"]["closed"], **NATIVE).recover()) == source


def test_replay_rejects_a_valid_flat_construction_with_the_same_text_and_reading():
    source = "Call me, Jo."
    record = construct_punctuation(source, **NATIVE)
    flat = construct_text(source, **NATIVE)
    assert "".join(flat.recover()) == source
    assert replay_punctuation(json.loads(json.dumps(record)), **NATIVE) == record
    record["geometry"]["closed"] = closed_record(flat, **NATIVE)
    with pytest.raises(ValueError):
        replay_punctuation(record, **NATIVE)


def test_cli_constructs_and_replays_geometry_and_keeps_old_readings(tmp_path, capsys):
    args = ["--ucns-source-root", NATIVE["ucns_source_root"]] if NATIVE["ucns_source_root"] else []
    source = 'He said, “Wait—”'
    main([source, *args])
    output = capsys.readouterr().out
    record = json.loads(output)
    assert "".join(replay_closed(record["geometry"]["closed"], **NATIVE).recover()) == source
    path = tmp_path / "punctuation.json"
    path.write_text(output)
    main(["--replay", str(path), *args])
    assert capsys.readouterr().out == output
    del record["geometry"]
    assert record == parse_punctuation(source) == replay_punctuation(record)
