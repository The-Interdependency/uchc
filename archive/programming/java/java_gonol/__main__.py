# ratios: loc_comments=53:2 imports_exports=6:1 calls_definitions=33:3
"""Construct and verify Java UCHC records or recover their exact input bytes."""
import argparse
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from . import construct, replay


def _unique_members(pairs):
    record = dict(pairs)
    if len(record) != len(pairs):
        raise ValueError("duplicate JSON member in Java construct")
    return record


def _write_new(path, data):
    """Publish complete bytes atomically and never overwrite an existing target."""
    staged = NamedTemporaryFile(dir=path.parent, delete=False)
    temporary = Path(staged.name)
    try:
        with staged:
            staged.write(data)
        os.link(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    build = commands.add_parser("build", help="construct one UTF-8 source file")
    build.add_argument("input", type=Path)
    build.add_argument("output", type=Path)
    build.add_argument("--source-id", help="portable source identity (default: input basename)")
    build.add_argument("--bindings", action="store_true", help="require the static integer method profile")
    verify = commands.add_parser("verify", help="check all recorded geometry and provenance")
    verify.add_argument("input", type=Path)
    verify.add_argument("--original", type=Path, help="also compare against independent source bytes")
    recover = commands.add_parser("recover", help="write verified source bytes")
    recover.add_argument("input", type=Path)
    recover.add_argument("output", type=Path)
    args = parser.parse_args(argv)
    try:
        data = args.input.read_bytes()
        if args.action == "build":
            identity = args.input.name if args.source_id is None else args.source_id
            record = construct(data, source_id=identity, bindings=args.bindings)
            payload = json.dumps(record, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
            _write_new(args.output, (payload + "\n").encode("ascii"))
        else:
            record = json.loads(data, object_pairs_hook=_unique_members)
            original = args.original.read_bytes() if args.action == "verify" and args.original else None
            recovered = replay(record, original=original)
            if args.action == "recover":
                _write_new(args.output, recovered)
        print(record["receipt"])
    except (OSError, ValueError, ImportError) as exc:
        parser.exit(1, f"java_gonol: {exc}\n")


if __name__ == "__main__":
    main()
# ratios: loc_comments=53:2 imports_exports=6:1 calls_definitions=33:3
