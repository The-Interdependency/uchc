"""Cross-check historical readings against the installed punctuation constructor."""
from copy import deepcopy
from importlib.metadata import distribution
import json

import pytest

from uchc_halving import replay_closed


def test_reporting_subject_and_paragraphs_survive_the_installed_round_trip(tmp_path, capsys):
    command, = distribution("uchc").entry_points.select(name="uchc-punctuation")
    run = command.load()
    turn = 'Jo and Mira said, “Go!”'
    text = turn + "\n\nWait,\n\nLee."
    run([text])
    constructed = json.loads(capsys.readouterr().out)
    native = replay_closed(constructed.pop("geometry")["closed"])
    assert "".join(native.recover()) == text
    assert ["".join(p.interior.recover()) for p in native.participants] == [
        turn, "\n", "\n", "Wait", ",", "\n", "\n", "Lee.",
    ]
    turn_frame = native.participants[0].interior
    assert ["".join(p.interior.recover()) for p in turn_frame.participants] == [
        "Jo and Mira said", ",", " ", "“Go!”",
    ]

    run(["--reading", text])
    reading = json.loads(capsys.readouterr().out)
    assert reading == constructed
    quote, = [e for e in reading["events"] if e["rule"] == "quote.span"]
    assert text[slice(*quote["reporting_subject"])] == "Jo and Mira"
    assert quote["speaker"] is None
    assert all(e["rule"] != "comma.vocative" for e in reading["events"])

    path = tmp_path / "reading.json"
    path.write_text(json.dumps(reading))
    run(["--replay", str(path)])
    assert json.loads(capsys.readouterr().out) == reading

    # Keep the entire text and its digest intact. Substitute one speaker or move
    # the quote's scope to a different paragraph. Neither record may replay.
    for field, altered in (("speaker", [7, 11]), ("scope", [32, 35])):
        forged = deepcopy(reading)
        forged["events"][reading["events"].index(quote)][field] = altered
        path.write_text(json.dumps(forged))
        with pytest.raises(SystemExit) as rejected:
            run(["--replay", str(path)])
        assert rejected.value.code == 2
        assert "differs from its reconstructed reading" in capsys.readouterr().err
