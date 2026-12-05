"""Construct and replay source, or export a verified UCHC view to Mermaid."""
import argparse
import json
import os
from pathlib import Path
import tempfile

from . import construct, projection, replay
from .exporter import export_mermaid


def unique(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate JSON member: {key}")
        obj[key] = value
    return obj


def _save_diagram(path, diagram):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        temporary = Path(handle.name)
        try:
            handle.write(diagram.encode("utf-8"))
            handle.close()
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["construct", "recover", "project", "export"])
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--view", help="structural view, e.g. occurrence, relations, affixiation")
    parser.add_argument("--field", type=Path, help="field directory for a field-bound English reading")
    args = parser.parse_args(argv)
    if (args.action == "export") != bool(args.view):
        parser.error("supply --view when using export")
    if args.field is not None and args.action != "export":
        parser.error("--field requires export")
    try:
        if args.action == "construct":
            out = construct(args.input.read_bytes(), source_id=str(args.input))
        else:
            record = json.loads(args.input.read_text(encoding="utf-8"), object_pairs_hook=unique)
            if args.action == "export":
                if args.output.exists() and args.input.samefile(args.output):
                    raise ValueError("input record and diagram must use separate files")
                diagram = export_mermaid(record, args.view, field=args.field)
                _save_diagram(args.output, diagram)
                return
            if args.action == "recover":
                args.output.write_bytes(replay(record))
                return
            out = projection(record)
        args.output.write_text(json.dumps(out, ensure_ascii=True, sort_keys=True, indent=2)+"\n",
                               encoding="utf-8")
    except (ValueError, OSError, ImportError) as exc:
        parser.exit(2, f"{args.action} refused: {exc}\n")


if __name__ == "__main__":
    main()
