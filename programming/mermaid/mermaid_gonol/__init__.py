# ratios: loc_comments=133:4 imports_exports=8:6 calls_definitions=54:6
"""Bounded Mermaid flowchart source and explicit relation candidate."""
from __future__ import annotations
from collections import Counter
from hashlib import sha256
from importlib import import_module
from pathlib import Path
import json
import re

from uchc_halving._archive import expected_source_wire

PROFILE = "mermaid.flowchart/1"
UCNS_COMMIT = "835f889c49df9ad467a80517fab03e8ea272ffb5"
NATIVE_MODULES = {
    "public_gonol": "2da287ce9691b494fc921d14684a3bf7e0633f3a579ea040e3b6ddbaf0d92f27",
    "scalar_bearing": "e2f31f51676974b1d40379c7ff211926c86d9d6a9f37bd8c36c14dff17215013",
    "unicode_gonol": "5360325a51418835f6a4a3c037253ed79b35b2820073cf080ccda9d52cff0c5c",
}
ID = r"[A-Za-z_][A-Za-z0-9_]*"
NODE = rf'({ID})(?:\["([^"\r\n]*)"\])?'
EDGE = re.compile(rf"{NODE}\s*(<-->|-->)\s*(?:\|([^|\r\n]*)\|\s*)?{NODE}")
SINGLE = re.compile(NODE)
RESERVED = {"end", "subgraph", "direction", "style", "class", "classDef", "click",
            "linkStyle", "flowchart", "graph"}

def wire(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False).encode("ascii")

def geometry():
    for name, digest in NATIVE_MODULES.items():
        module = import_module(f"ucns.{name}")
        if sha256(Path(module.__file__).read_bytes()).hexdigest() != digest:
            raise ValueError(f"UCNS pin mismatch: {name}")
    return import_module("ucns.unicode_gonol")

def relations(text):
    """Read explicit relations only; positions are Unicode scalar offsets."""
    groups, nodes, edges, scopes = {}, {}, [], []
    direction = None
    offset = 0
    for raw in text.splitlines(keepends=True):
        line = raw.strip()
        start = offset + len(raw) - len(raw.lstrip())
        span = [start, start + len(line)]
        offset += len(raw)
        if not line or line.startswith("%%") and not line.startswith("%%{"):
            continue
        if direction is None:
            match = re.fullmatch(r"(?:flowchart|graph)\s+(TD|TB|BT|LR|RL)", line)
            if not match:
                raise ValueError(f"unsupported header at {start}")
            direction = match[1]
            continue
        if line == "end":
            if not scopes:
                raise ValueError(f"unmatched end at {start}")
            groups[scopes.pop()]["end_span"] = span
            continue
        group = re.fullmatch(rf"subgraph\s+({ID})", line)
        if group:
            ident = group[1]
            if ident in groups or ident in nodes or ident in RESERVED:
                raise ValueError(f"ambiguous group at {start}")
            groups[ident] = {"parent": scopes[-1] if scopes else None, "span": span}
            scopes.append(ident)
            continue
        match = EDGE.fullmatch(line)
        single = SINGLE.fullmatch(line)
        if match:
            a, al, arrow, label, b, bl = match.groups()
            mentions = [(a, al, 1), (b, bl, 5)]
        elif single:
            mentions = [(*single.groups(), 1)]
        else:
            raise ValueError(f"unsupported statement at {start}")
        for ident, label_text, group_index in mentions:
            if ident in RESERVED or ident in groups:
                raise ValueError(f"ambiguous node at {start}")
            scope = scopes[-1] if scopes else None
            if ident not in nodes:
                nodes[ident] = {"label": label_text, "scope": scope, "mentions": []}
            node = nodes[ident]
            if label_text is not None:
                if node["label"] is not None and label_text != node["label"]:
                    raise ValueError(f"conflicting labels at {start}")
                node["label"] = label_text
            # A reference outside a declaration's group does not relocate it.
            if scope is not None and node["scope"] != scope:
                raise ValueError(f"ambiguous cross-scope placement at {start}")
            m = match if match else single
            node["mentions"].append([start + m.start(group_index), start + m.end(group_index)])
        if match:
            edges.append({"source": a, "target": b, "direction": arrow,
                          "label": label, "scope": scopes[-1] if scopes else None,
                          "span": span})
    if direction is None or scopes:
        raise ValueError("missing header or unclosed subgraph")
    return {"layout": direction, "nodes": nodes, "groups": groups, "edges": edges}

def construct(data, *, source_id):
    if type(data) is not bytes or not isinstance(source_id, str) or not source_id:
        raise ValueError("source bytes and identity required")
    text = data.decode("utf-8")
    native = geometry()
    glyphs = {}
    for char in sorted(set(text)):
        glyph = native.unicode_glyph_gonol(char)
        glyphs[str(glyph.scalar)] = {"utf32be": glyph.utf32_be.hex(),
            "utf8": glyph.utf8.hex(), "turn": [glyph.turn.numerator, glyph.turn.denominator],
            "receipt": glyph.receipt}
    result = {"profile": PROFILE, "ucns_commit": UCNS_COMMIT, "source_id": source_id,
              "source_sha256": sha256(data).hexdigest(), "glyphs": glyphs,
              "occurrences": list(map(ord, text)), "relations": relations(text)}
    result["receipt"] = sha256(wire(result)).hexdigest()
    return result

def replay(record, *, original=None):
    try:
        parts = [bytes.fromhex(record["glyphs"][str(s)]["utf32be"]) for s in record["occurrences"]]
        if any(len(p) != 4 for p in parts):
            raise ValueError("invalid diameter")
        data = b"".join(parts).decode("utf-32be").encode("utf-8")
        if original is not None and data != original:
            raise ValueError("source mismatch")
        expected = construct(data, source_id=record["source_id"])
        if expected_source_wire(expected, record["ucns_commit"], wire) != wire(record):
            raise ValueError("replay mismatch")
        return data
    except (KeyError, TypeError, AttributeError) as exc:
        raise ValueError("malformed construct") from exc

def projection(record):
    """Replay first; ignore layout and source formatting, retain edge multiplicity."""
    replay(record)
    r = record["relations"]
    edges = Counter()
    for e in r["edges"]:
        a, b = e["source"], e["target"]
        if e["direction"] == "<-->":
            a, b = sorted((a, b))
        edges[(a, b, e["direction"], e["label"], e["scope"])] += 1
    return {"nodes": {k: [k if v["label"] is None else v["label"], v["scope"]] for k,v in r["nodes"].items()},
            "groups": {k:v["parent"] for k,v in r["groups"].items()},
            "edges": sorted([[*k, v] for k,v in edges.items()], key=wire)}
# ratios: loc_comments=133:4 imports_exports=8:6 calls_definitions=54:6
