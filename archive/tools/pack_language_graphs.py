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


def _json(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False)


def _pool_bytes(header, nodes, frames, declarations, glyphs):
    # One content-addressed item per line keeps the decompressed graph inspectable.
    def table(rows):
        return ",\n".join(_json(key) + ":" + _json(rows[key]) for key in sorted(rows))
    raw = ('{"format":1,"header":' + _json(header) + ',"nodes":{\n' + table(nodes)
            + '\n},"frames":{\n' + table(frames) + '\n},"declarations":' + _json(declarations) + ',"glyphs":' + _json(glyphs) + '}\n').encode("ascii")
    packed = lzma.compress(raw, format=lzma.FORMAT_XZ, check=lzma.CHECK_CRC64, preset=4)
    # The JSON envelope also participates in the package and corpus SHA-256 inventories.
    return (_json({"compression": "xz+base64", "data": base64.b64encode(packed).decode("ascii")}) + "\n").encode("ascii")


def build(language, data):
    """Preserve every byte-equivalent packet while storing shared native nodes once."""
    definitions = (data / "parts" / (language + ".json")).read_bytes()
    catalog = json.loads(definitions)
    if catalog["language"] != language or not catalog["parts"]:
        raise ValueError(f"{language}: expected a nonempty language inventory")
    nodes, frames = {}, {}
    header = None

    def insert(packet):
        nonlocal header
        graph = packet["graph"]
        root = graph["root"]
        if root in frames:
            raise ValueError(f"{language}: duplicate catalog root {root}")
        current_header = {
            "packet": {key: val for key, val in packet.items() if key not in ("graph", "vectors")},
            "graph": {key: val for key, val in graph.items() if key not in ("nodes", "receipt", "root")},
        }
        if header is None:
            header = current_header
        elif header != current_header:
            raise ValueError(f"{language}: a spelling changed the native packet format or authority")
        order = []
        for node in graph["nodes"]:
            identity, interior = node["receipt"], node["construction"]
            if nodes.setdefault(identity, interior) != interior:
                raise ValueError(f"{language}: conflicting native interiors for one digest")
            order.append(identity)
        frames[root] = [graph["receipt"], order, packet["vectors"]]
        return root

    for item in catalog["parts"]:
        spelling = item["spelling"]
        root = insert(closed_record(spelling_slots(language, spelling)))
        if root != item["root"]:
            raise ValueError(f"{language}: wrong spelling root for {spelling!r}")
    declarations = {
        kind: [insert(encode_record(_declaration_payload(language, kind, row))) for row in catalog.get(kind, ())]
        for kind in ("families", "externals")
    }
    glyphs = {}
    void = LanguageVoid(language)
    for char in sorted(set("".join(part["spelling"] for part in catalog["parts"]))):
        glyph = void.describe(char)
        glyphs[char] = {"root": insert(glyph["identity"]), "placement": glyph["placement"], "glyph": glyph["glyph"]}
    archive = _pool_bytes(header, nodes, frames, declarations, glyphs)
    identity = {
        "parts_sha256": sha256(definitions).hexdigest(),
        "graphs_sha256": sha256(archive).hexdigest(),
        "parts": len(catalog["parts"]), "nodes": len(nodes),
        "declarations": sum(map(len, declarations.values())), "glyphs": len(glyphs),
    }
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
    files[args.data / "catalog.json"] = (json.dumps({"format": 1, "languages": languages},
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
