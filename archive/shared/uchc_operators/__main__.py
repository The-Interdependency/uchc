# SPDX-License-Identifier: FSL-1.1-ALv2
"""Resolve mathematical and logical notation with explicit context.

For example, run uchc-operators 'p ^ q' to see the question about its meaning.
Pass --help for evaluation, definition, answer, and replay arguments.
"""

import argparse
import json
import math
from pathlib import Path
import sys

from . import SCHEMA, answer, definitions, replay, resolve, resolve_closed


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON field {key!r}.")
        result[key] = value
    return result


def _reject_constant(text):
    raise ValueError(f"Invalid JSON number {text!r}.")


def _finite_number(text):
    value = float(text)
    if not math.isfinite(value):
        _reject_constant(text)
    return value


def _json(text):
    return json.loads(text, object_pairs_hook=_unique_object,
                      parse_constant=_reject_constant, parse_float=_finite_number)


def _load(path):
    return _json(path.read_bytes().decode("utf-8"))


class _Arguments(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError(message)


class _Once(argparse.Action):
    def __call__(self, parser, namespace, value, option_string=None):
        if getattr(namespace, self.dest) is not None:
            parser.error(f"Supply {option_string} only once.")
        setattr(namespace, self.dest, value)


def _arguments(argv):
    parser = _Arguments(description=__doc__, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--definitions", action=_Once, metavar="PROFILE", help="show a notation profile's operator catalog")
    mode.add_argument("--answer", action=_Once, type=Path, metavar="FILE", help="answer the question in a saved reading")
    mode.add_argument("--replay", action=_Once, type=Path, metavar="FILE", help="verify a saved reading")
    parser.add_argument("expression", nargs="?", help="expression source, defaults to UTF-8 standard input")
    parser.add_argument("--profile", action=_Once, help="notation profile, rational or boolean")
    parser.add_argument("--bindings", action=_Once, metavar="JSON", help="object binding names to exact values")
    parser.add_argument("--value", action=_Once, metavar="JSON", help="answer as JSON, including quotes for a profile name")
    parser.add_argument("--closed", action=_Once, type=Path, metavar="FILE", help="original UCHC closed text construction")
    parser.add_argument("--ucns-source-root", action=_Once, type=Path, help="pinned UCNS source for a closed construction")
    args = parser.parse_args(argv)
    if args.ucns_source_root is not None and args.closed is None:
        parser.error("--ucns-source-root requires --closed")
    if (args.answer is None) != (args.value is None):
        parser.error("--answer and --value must be supplied together")
    if args.definitions is not None and args.closed is not None:
        parser.error("--definitions cannot take a closed construction")
    if any(value is not None for value in (args.definitions, args.replay, args.answer)):
        if any(value is not None for value in (args.expression, args.profile, args.bindings)):
            parser.error("catalog, replay and answer modes do not take expression, profile or binding overrides")
    if args.closed is not None and args.expression is not None:
        parser.error("supply one source using the expression argument or --closed")
    return args


def _run(args):
    if args.definitions is not None:
        return {"schema": SCHEMA, "status": "catalog", "profile": args.definitions,
                "definitions": definitions(args.definitions)}
    construction = _load(args.closed) if args.closed is not None else None
    if args.closed is not None and not isinstance(construction, dict):
        raise ValueError("A closed construction must be a JSON object.")
    kwargs = {"construction": construction, "ucns_source_root": args.ucns_source_root}
    if args.replay is not None:
        return replay(_load(args.replay), **kwargs)
    if args.answer is not None:
        return answer(_load(args.answer), _json(args.value), **kwargs)
    bindings = {} if args.bindings is None else _json(args.bindings)
    if not isinstance(bindings, dict):
        raise ValueError("--bindings requires a JSON object.")
    if construction is not None:
        return resolve_closed(construction, profile=args.profile, bindings=bindings,
                              ucns_source_root=args.ucns_source_root)
    source = args.expression if args.expression is not None else sys.stdin.buffer.read().decode("utf-8")
    return resolve(source, profile=args.profile, bindings=bindings)


def main(argv=None):
    """Print one JSON response. Exit 2 for a question and 1 for a rejected request."""
    try:
        record = _run(_arguments(argv))
    except (ValueError, TypeError, OSError, OverflowError, RecursionError) as error:
        record = {"status": "invalid", "reason": str(error)}
    print(json.dumps(record, ensure_ascii=True, sort_keys=True, allow_nan=False))
    return {"evaluated": 0, "catalog": 0, "needs_context": 2}.get(record["status"], 1)


if __name__ == "__main__":
    raise SystemExit(main())
