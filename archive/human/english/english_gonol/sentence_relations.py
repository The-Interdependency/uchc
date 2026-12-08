# SPDX-License-Identifier: FSL-1.1-ALv2
"""Source-backed English state, location and boundary readings for one declarative clause."""

import argparse
import json

from ._relation_clauses import read_clause
from .structural_rules import Part, canonical, segment

ROLES = ("state", "between", "own_boundary", "separates")
PROFILE = "uchc.english.sentence-relations/1"


def _construct(text, parts, structural_input=None, *, admitted=True):
    tokens = [part for part in parts if not part.text.isspace()]
    if tokens and "sentence-close" in tokens[-1].roles and tokens[-1].text == ".":
        tokens.pop()
    reading = read_clause(text, tokens) if admitted and tokens else None
    roles = {key: reading.get(key) if reading else None for key in ROLES}
    record = {
        "profile": PROFILE,
        "source": text,
        "standing": "recognized" if reading else "unsupported",
        "subject": reading["subject"] if reading else None,
        **roles,
        "unresolved": [key for key in roles if roles[key] is None],
    }
    if structural_input is not None:
        record["structural_input"] = structural_input
    if not reading:
        record["reason"] = "outside-clause-profile" if admitted else "participant-admission-required"
    return record


def construct(text, *, field=None):
    """Recover supported relations from exact English text, optionally enforcing field admission."""
    if field is None:
        return _construct(text, segment(text))
    return from_structural(field, field.construct(text))


def from_structural(field, query):
    """Read the occurrences of a verified UCHC structural query at their original offsets."""
    verified = field.replay(query)
    text = verified["source"]
    parts = []
    for item in verified["parts"]:
        start, end = item["start"], item["end"]
        function = item["function"]
        parts.append(Part(item["kind"], text[start:end], start, end,
                          tuple(function["roles"]), function["closure"]))
    provenance = {"receipt_sha256": verified["receipt_sha256"],
                  "boundary_decisions": verified["boundary_decisions"]}
    return _construct(text, parts, provenance, admitted=not verified["refusals"])


def replay(record, *, field=None):
    """Reconstruct the source reading, including the original field binding when present."""
    if not isinstance(record, dict) or not isinstance(record.get("source"), str):
        raise ValueError("invalid sentence relation record")
    if "structural_input" in record:
        binding = record["structural_input"]
        if field is None or not isinstance(binding, dict) or "boundary_decisions" not in binding:
            raise ValueError("verified structural input required")
        query = field.construct(record["source"], boundary_decisions=binding["boundary_decisions"])
        expected = from_structural(field, query)
    else:
        if field is not None:
            raise ValueError("sentence relation record has no structural binding")
        expected = construct(record["source"])
    if canonical(expected) != canonical(record):
        raise ValueError("sentence relation replay mismatch")
    return expected


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("text", help="one quoted English sentence")
    parser.add_argument("--field", help="verified structural field directory")
    args = parser.parse_args(argv)
    if args.field:
        from .structural_query import StructuralField
        with StructuralField(args.field) as field:
            result = construct(args.text, field=field)
    else:
        result = construct(args.text)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
