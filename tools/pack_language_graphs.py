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
from uchc_halving import closed_record, _native, _V2_COMMIT, _V2_SOURCES
from uchc_halving._archive import historical_endpoint


DATA = Path(__file__).resolve().parents[1] / "shared/uchc_construction/data"


FROZEN = {
    "c": "6326be36a6f996c3dc030b26dc21a9ce0669bba81b459c13c91b7e822a973358",
    "cpp": "83b620d20ae21b14ba61506656dc47e5127b5c0432b0e970b3be5bfe059757e2",
    "fortran": "5129402183b2a76728cc47f92f77945cd175c7090a178555e36829d54d8b05ec",
    "java": "adea187378f0fe78f104b27df43226670e94b8952abbbd2c24bfb86e4cea2444",
    "python": "2db67a36b4ffd162f0bb766bf3134f900b7a7b39e950202f60d85f6e28a0a86f",
    "ruby": "79d38b8e18399c384c08030a664387bbb07ac3f50cd666a7cb0fb557e4c37e07",
    "rust": "d39cb6f523347091c4f31aea4515e026174451d489431609748b19777fdeed88",
    "typescript": "3bf7f96ee08ddc85e64414f8118013aaa3402c609032b72448dc8a559f4219ed",
}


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


def build(language, data, *, compare_frozen=False):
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
        if compare_frozen:
            # Reproduce the frozen catalog wire format only. The archive metadata
            # identifies the historical format, never the live geometry producer.
            packet["vectors"]["placement_endpoint"] = historical_endpoint(
                graph, _native(None).scalar_bearing.unicode_scalar_turn)
            packet["geometry_authority"] = dict(repository="The-Interdependency/ucns",
                                                commit=_V2_COMMIT, source_sha256s=_V2_SOURCES)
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
        # Only compare historical bytes against the original immutable catalog.
        # Newly written archives always identify the current producer.
        frozen = (args.check and sha256((args.data / "graphs" / (language + ".json")).read_bytes()).hexdigest()
                  == FROZEN[language])
        archive, identity = build(language, args.data, compare_frozen=frozen)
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
