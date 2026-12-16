# ratios: loc_comments=132:10 imports_exports=13:4 calls_definitions=63:8
"""English punctuation definitions applied to occurrences in their written context.

Run `python -m english_gonol.punctuation --help` for source analysis and replay.
String offsets index Unicode scalars, starting at zero and excluding the end.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
import unicodedata

from .punctuation_boundaries import boundary_events
from .punctuation_commas import comma_events
from .punctuation_defs import RULES, definitions, event
from .structural_rules import canonical, segment


PROFILE = "english.punctuation/1"
CONTRACTION = re.compile(r"(?:n['’]t|['’](?:ll|ve|re|m|d))$", re.IGNORECASE)
LOCAL_RULES = {"decimal-separator": "period.decimal", "abbreviation": "period.abbreviation",
               "unresolved-period": "period.unresolved", "unresolved-dot-run": "period.unresolved"}


def _lexical_events(parts, identified):
    for part in parts:
        if part.kind == "word":
            word = part.text.casefold().replace("’", "'")
            contraction_at = None
            if word == "let's" or CONTRACTION.search(word):
                contraction_at = part.start + max(part.text.rfind("'"), part.text.rfind("’"))
            for offset, char in enumerate(part.text, part.start):
                if char in "'’":
                    rule = "apostrophe.contraction" if offset == contraction_at else "apostrophe.unresolved"
                elif char in "-‐":
                    rule = "hyphen.join"
                else:
                    continue
                yield event(rule, offset, offset + 1, scope=(part.start, part.end))
            continue
        if part.start in identified or not unicodedata.category(part.text).startswith("P"):
            continue
        rule = LOCAL_RULES.get(part.roles[0])
        if rule is None:
            if part.text in "'’":
                rule = "apostrophe.unresolved"
            elif part.text == "/":
                rule = "slash.unresolved"
            else:
                rule = "punctuation.unresolved"
        yield event(rule, part.start, part.end, scope=part.group)


def _reading(text):
    parts = segment(text)
    boundaries = boundary_events(text, parts)
    events = [*boundaries, *comma_events(text, parts, boundaries)]
    marked = set()
    for item in events:
        if not item["rule"].startswith(("argument.", "ellipsis.question")):
            marked.update(range(item["start"], item["end"]))
        if "closer" in item and item["closer"] is not None:
            marked.update(range(*item["closer"]))
        for span in item.get("delimiters", ()):
            marked.update(range(*span))
    events.extend(_lexical_events(parts, marked))
    events.sort(key=lambda e: (e["start"], e["end"], e["rule"]))
    used = {item["rule"] for item in events}
    used.update(option for item in events for option in item.get("alternatives", ()) if option in RULES)
    return {"profile": PROFILE, "source": text,
            "source_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
            "definitions": definitions(used), "events": events}


def _public_reading(record):
    # Version 1 predates geometric interruption scope; preserve legacy replay.
    for event in record["events"]:
        if event["rule"] == "dash.interruption":
            event.pop("scope", None)
    return record


def parse_punctuation(text):
    """Return the original version 1 definitions and occurrence ranges."""
    return _public_reading(_reading(text))


def construct_punctuation(text, *, ucns_source_root=None, legacy=False):
    """Apply each supported punctuation function to the native ordinal geometry."""
    from .punctuation_geometry import geometry

    reading = _reading(text)
    reading["geometry"] = geometry(reading, ucns_source_root=ucns_source_root, legacy=legacy)
    return _public_reading(reading)


def replay_punctuation(record, *, ucns_source_root=None):
    """Reparse the source and reject any changed evidence, role, or definition."""
    if not isinstance(record, dict) or record.get("profile") != PROFILE:
        raise ValueError("unsupported English punctuation profile")
    if "geometry" in record:
        geometry = record["geometry"]
        if not isinstance(geometry, dict):
            raise ValueError("invalid punctuation geometry")
        computed = construct_punctuation(record.get("source"), ucns_source_root=ucns_source_root,
                                         legacy=geometry.get("profile") == "english.punctuation.geometry/1")
        saved = geometry.get("closed")
        if saved is not None and saved != computed["geometry"]["closed"]:
            # Earlier UCNS archives use a different endpoint spelling. Verify
            # the original vectors before comparing the entire rebuilt frame.
            from .unicode_construction import closed_record, replay_closed
            obj = replay_closed(saved, ucns_source_root=ucns_source_root)
            current = closed_record(obj, ucns_source_root=ucns_source_root)
            if canonical(current) != canonical(computed["geometry"]["closed"]):
                raise ValueError("punctuation geometry differs from its reconstructed reading")
            computed["geometry"]["closed"] = saved
    else:
        computed = parse_punctuation(record.get("source"))
    try:
        matches = canonical(record) == canonical(computed)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("invalid punctuation record") from exc
    if not matches:
        raise ValueError("punctuation record differs from its reconstructed reading")
    return computed


def _unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate key in punctuation record")
    return obj


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("text", nargs="?", help="English text; defaults to UTF-8 standard input")
    group.add_argument("--file", type=Path, help="parse a UTF-8 text file with exact line endings")
    group.add_argument("--replay", type=Path, help="verify a saved punctuation record")
    group.add_argument("--definitions", action="store_true", help="list all definition IDs and sources")
    parser.add_argument("--reading", action="store_true", help="emit the reading without geometry")
    parser.add_argument("--ucns-source-root", type=Path, help="use a local pinned UCNS checkout")
    args = parser.parse_args(argv)
    try:
        if args.definitions:
            result = {"profile": PROFILE, "definitions": definitions(RULES)}
        elif args.replay is not None:
            record = json.loads(args.replay.read_bytes().decode("utf-8"), object_pairs_hook=_unique_object)
            result = replay_punctuation(record, ucns_source_root=args.ucns_source_root)
        else:
            source = args.text
            if source is None:
                data = args.file.read_bytes() if args.file is not None else sys.stdin.buffer.read()
                source = data.decode("utf-8")
            result = (parse_punctuation(source) if args.reading else
                      construct_punctuation(source, ucns_source_root=args.ucns_source_root))
    except (ValueError, OSError) as exc:
        parser.exit(2, f"{parser.prog}: {exc}\n")
    print(json.dumps(result, ensure_ascii=True, sort_keys=True))


if __name__ == "__main__":
    main()
# ratios: loc_comments=132:10 imports_exports=13:4 calls_definitions=63:8
