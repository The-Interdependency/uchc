#!/usr/bin/env python3
"""Build or verify the native spelling records shipped with the language parts catalog."""
import argparse
import base64
from hashlib import sha256
import json
import lzma
from pathlib import Path

from uchc_construction import SUPPORTED_LANGUAGES, LanguageVoid, spelling_slots
from uchc_construction.records import encode_record
from uchc_construction.parts import _declaration_payload
from uchc_halving import closed_record


DATA = Path(__file__).resolve().parents[1] / "shared/uchc_construction/data"


def build(language, data):
    definitions = (data / "parts" / (language + ".json")).read_bytes()
    catalog = json.loads(definitions)
    if catalog["language"] != language:
        raise ValueError("wrong catalog language")
    parts = [closed_record(spelling_slots(language, item["spelling"])) for item in catalog["parts"]]
    declarations = {
        kind: [encode_record(_declaration_payload(language, kind, row)) for row in catalog.get(kind, ())]
        for kind in ("families", "externals")
    }
    void = LanguageVoid(language)
    letters = sorted(set("".join(part["spelling"] for part in catalog["parts"])))
    glyphs = {char: void.describe(char) for char in letters}
    pool = dict(format=2, parts=parts, declarations=declarations, glyphs=glyphs)
    raw = json.dumps(pool, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")
    compressed = base64.b64encode(lzma.compress(raw, preset=3)).decode("ascii")
    archive = (json.dumps(dict(compression="xz+base64", data=compressed)) + "\n").encode("ascii")
    identity = dict(parts_sha256=sha256(definitions).hexdigest(), graphs_sha256=sha256(archive).hexdigest(),
                    parts=len(parts), declarations=sum(map(len, declarations.values())), glyphs=len(glyphs))
    return archive, identity


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=DATA)
    parser.add_argument("--check", action="store_true", help="compare every byte without changing files")
    args = parser.parse_args()
    files, languages = {}, {}
    for language in SUPPORTED_LANGUAGES:
        archive, identity = build(language, args.data)
        files[args.data / "graphs" / (language + ".json")] = archive
        languages[language] = identity
    files[args.data / "catalog.json"] = (json.dumps({"format": 2, "languages": languages},
                                                    sort_keys=True, indent=2) + "\n").encode("ascii")
    for path, data in files.items():
        if args.check:
            if path.read_bytes() != data:
                raise SystemExit(f"language construction bytes differ: {path}")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
    print(json.dumps(languages, sort_keys=True))


if __name__ == "__main__":
    main()
