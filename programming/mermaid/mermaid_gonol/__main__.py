"""Command line for construction and verified replay."""
import argparse
import json
from pathlib import Path
from . import construct, replay, projection

def unique(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate JSON member: {key}")
        obj[key] = value
    return obj

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["construct", "recover", "project"])
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.action == "construct":
        out = construct(args.input.read_bytes(), source_id=str(args.input))
    else:
        record = json.loads(args.input.read_text(encoding="utf-8"), object_pairs_hook=unique)
        if args.action == "recover":
            args.output.write_bytes(replay(record))
            return
        out = projection(record)
    args.output.write_text(json.dumps(out, ensure_ascii=True, sort_keys=True, indent=2)+"\n", encoding="utf-8")

if __name__ == "__main__":
    main()
