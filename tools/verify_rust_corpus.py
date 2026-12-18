"""Verify native Rust recovery and compiler observations at the pinned corpus.

Read the historical corpus's source inventory and compiler expectations without
requiring historical construction identity metadata from the current producer.
The immutable Stack compiler probe is reused, not its historical qualifier.
"""
import argparse
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import subprocess

from rust_gonol import construct, replay


def git(checkout, *args):
    return subprocess.check_output(["git", "--no-replace-objects", "-C", str(checkout), *args])


def recover_sources(checkout, revision):
    """Recover every regular Rust source byte from the exact corpus Git tree."""
    rows, sources = [], {}
    for entry in git(checkout, "ls-tree", "-rz", revision).split(b"\0"):
        if not entry.endswith(b".rs"):
            continue
        header, filename = entry.split(b"\t", 1)
        mode, kind, blob = header.decode("ascii").split()
        path = filename.decode("utf-8")
        if kind != "blob" or mode != "100644":
            raise ValueError(f"expected a regular Rust source file at {path}")
        original = git(checkout, "cat-file", "blob", blob)
        construction = construct(original, source_id=path)
        recovered = replay(construction, original=original)
        if recovered != original:
            raise ValueError(f"Rust source replay failed at {path}")
        rows.append({"path": path, "blob": blob, "bytes": len(original),
                     "source_sha256": sha256(recovered).hexdigest()})
        sources[path] = recovered
    return rows, sources


def qualify(checkout, forge):
    probe_path = forge / "research/rust-gonol/qualify.py"
    spec = importlib.util.spec_from_file_location("rust_width_compiler_probe", probe_path)
    probe = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(probe)
    historical = json.loads((probe_path.parent / "evidence/unicode-width.json").read_bytes())
    revision = probe.REVISION
    if historical["commit"] != revision or git(checkout, "rev-parse", "HEAD").decode().strip() != revision:
        raise ValueError("unexpected Rust corpus revision")
    rows, sources = recover_sources(checkout, revision)
    expected_rows = [{key: row[key] for key in ("path", "blob", "bytes", "source_sha256")}
                     for row in historical["files"]]
    source_bytes = sum(row["bytes"] for row in rows)
    if rows != expected_rows or source_bytes != historical["source_bytes"]:
        raise ValueError("recovered Rust corpus differs from the pinned source inventory")
    library = {path: sources[path] for path in probe.LIBRARY}
    if {path: sha256(data).hexdigest() for path, data in library.items()} != probe.LIBRARY:
        raise ValueError("pinned Rust library differs")
    cases = {f"char:{point:x}": pair for point, pair in probe.SCALARS.items()}
    cases.update({"str:" + ",".join(format(ord(char), "x") for char in text): pair
                  for text, pair in probe.STRINGS.items()})
    baseline = probe.observe(library, cases)
    tables = library["src/tables.rs"]
    boundary = rb"else if c >= '\u{A0}'"
    if tables.count(boundary) != 2:
        raise ValueError("pinned narrow/CJK boundary changed")
    mutated = tables.replace(boundary, boundary.replace(b">=", b">"), 1)
    mutation = probe.observe({**library, "src/tables.rs": mutated}, cases)
    if baseline or mutation != {"char:a0": (-1, 1)}:
        raise ValueError(f"unexpected compiler observations: {baseline=}, {mutation=}")
    behavior = {"profile": "Rust 2021, cjk feature", "widths_per_input": 2,
                "scalar_inputs": len(probe.SCALARS), "string_inputs": len(probe.STRINGS),
                "baseline_disagreements": baseline, "mutation_table_sha256": sha256(mutated).hexdigest(),
                "mutation_disagreements": {key: list(value) for key, value in mutation.items()},
                "negative_width_means": "None"}
    if behavior != historical["behavior"]:
        raise ValueError("compiler evidence differs from the pinned observations")
    return {"repository": historical["repository"], "commit": revision, "files": rows,
            "source_bytes": source_bytes, "behavior": behavior}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    parser.add_argument("forge", type=Path)
    args = parser.parse_args()
    print(json.dumps(qualify(args.checkout, args.forge), indent=2, sort_keys=True))
