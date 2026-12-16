# SPDX-License-Identifier: FSL-1.1-ALv2
"""Resolve a written expression, ask for one missing input, and replay the answer.

Use resolve("a ^ b"), answer(record, "rational"), then answer each binding
question. resolve_closed accepts a verified UCHC scalar-text construction.
"""
# === CONTRACTS ===
# id: explicit_operator_context
#   given: exact expression text, an optional notation profile and named bindings
#   then: report a value, one source-addressed question, or a specific failure
# id: operator_replay
#   given: a detached reading and its originating construction when present
#   then: rebuild the reading and refuse drift in source, context, operations or outcome
# === END CONTRACTS ===
from dataclasses import asdict
from fractions import Fraction
import json
import re

from .operations import MAX_BITS, PROFILES, OutsideDomain, apply_operator
from .syntax import MAX_SOURCE, SyntaxIssue, parse

SCHEMA = "uchc.contextual-operators/1"
STATUS = {"invalid_expression": "invalid", "unsupported_operator": "unsupported", "resource_limit": "limit"}
RATIONAL_TEXT = re.compile(r"[+-]?(?:[0-9]+/[0-9]+|[0-9]+(?:\.[0-9]*)?|\.[0-9]+)\Z")


def _json(data):
    return json.dumps(data, sort_keys=True, ensure_ascii=True, allow_nan=False, separators=(",", ":"))


def definitions(profile):
    """Return the complete, JSON-ready catalog for the named notation."""
    if type(profile) is not str or profile not in PROFILES:
        raise ValueError("unknown notation profile")
    return [json.loads(_json(asdict(op))) for op in dict.fromkeys(PROFILES[profile].values())]


class _Stop(Exception):
    def __init__(self, status, reason, span):
        self.outcome = {"status": status, "reason": reason, "span": list(span)}


def _question(field, text, span, choices=()):
    return {"status": "needs_context", "question": {
        "field": field, "text": text, "span": list(span), "choices": list(choices)}}


class _MissingBinding(_Stop):
    def __init__(self, name, prompt, span, kind):
        self.outcome = _question(f"bindings.{name}", prompt, span, (True, False) if kind == "boolean" else ())


def _spec(node, profile):
    return PROFILES[profile][node.text, "prefix" if len(node.children) == 1 else "infix"]


def _operator_nodes(node):
    if node.kind == "operator":
        yield node
        for child in node.children:
            yield from _operator_nodes(child)


def _context_question(source, bindings):
    candidates = {}
    failures = []
    type_failures = []
    for profile in PROFILES:
        try:
            root = parse(source, profile)
            _check(root, None, profile, bindings, {})
            candidates[profile] = root
        except SyntaxIssue as error:
            failures.append(error)
        except _Stop as stop:
            type_failures.append(stop.outcome)
    if not candidates:
        if type_failures:
            return type_failures[0]
        error = next((e for e in failures if e.code != "unsupported_operator"), failures[0])
        if error.code == "unsupported_operator":
            mark = source[slice(*error.span)]
            return _question("profile", f"Which notation defines {mark!r} in this expression?",
                             error.span)
        return {"status": STATUS[error.code], "reason": str(error), "span": list(error.span)}
    if len(candidates) == 2:
        rational = {n.start: n for n in _operator_nodes(candidates["rational"])}
        for node in sorted(_operator_nodes(candidates["boolean"]), key=lambda n: n.start):
            other = rational.get(node.start)
            if other:
                left, right = _spec(other, "rational"), _spec(node, "boolean")
                if (left.name, left.inputs) != (right.name, right.inputs):
                    meaning = {"power": "raise a number to a power", "xor": "take exclusive-or"}
                    a = meaning.get(left.name, f"compare {left.inputs[0]} values")
                    b = meaning.get(right.name, f"compare {right.inputs[0]} values")
                    return _question("profile", f"Should {node.text!r} {a} or {b}?",
                                     (node.start, node.end), candidates)
    wording = ("Which notation governs this expression, rational arithmetic or Boolean logic?"
               if len(candidates) == 2 else
               f"Should I read this expression using the {next(iter(candidates))} notation?")
    return _question("profile", wording, (0, len(source)), candidates)


def _read_value(raw, expected, span):
    if expected == "boolean":
        if type(raw) is bool:
            return raw
        raise _Stop("invalid", "Expected a Boolean truth value.", span)
    if type(raw) is int:
        value = Fraction(raw)
    elif type(raw) is str and len(raw) <= MAX_SOURCE and RATIONAL_TEXT.fullmatch(raw):
        try:
            value = Fraction(raw)
        except ZeroDivisionError:
            raise _Stop("invalid", "A rational binding needs a nonzero denominator.", span) from None
    else:
        raise _Stop("invalid", "Expected an integer or exact decimal/fraction string.", span)
    if max(value.numerator.bit_length(), value.denominator.bit_length()) > MAX_BITS:
        raise _Stop("limit", f"A rational component exceeds {MAX_BITS} bits.", span)
    return value


def _check(node, expected, profile, bindings, types):
    span = node.start, node.end
    if node.kind == "name":
        kind = expected or ("boolean" if profile == "boolean" or type(bindings.get(node.text)) is bool
                            else "rational" if node.text in bindings else "unconstrained")
        if types.setdefault(node.text, kind) != kind:
            raise _Stop("invalid", f"{node.text!r} has incompatible operand roles.", span)
        if node.text in bindings:
            _read_value(bindings[node.text], kind, span)
        return
    if node.kind == "operator":
        op = _spec(node, profile)
        kind = op.output
    else:
        kind = "rational" if node.kind == "number" else "boolean"
    if (expected is not None and kind != expected) or (profile == "boolean" and kind != "boolean"):
        raise _Stop("invalid", f"This position requires a {expected or 'boolean'} value.", span)
    if node.kind == "operator":
        for child, operand_type in zip(node.children, op.inputs, strict=True):
            _check(child, operand_type, profile, bindings, types)
    elif node.kind == "number":
        _read_value(node.text, "rational", span)


def _evaluate(node, profile, bindings, types):
    span = node.start, node.end
    if node.kind == "name":
        kind = types[node.text]
        if node.text not in bindings:
            prompt = {
                "boolean": f"Is {node.text} true or false?",
                "rational": f"What exact rational value does {node.text} have?",
                "unconstrained": f"What exact rational number or Boolean truth value does {node.text} have?",
            }[kind]
            raise _MissingBinding(node.text, prompt, span, kind)
        return _read_value(bindings[node.text], kind, span)
    if node.kind == "number":
        return _read_value(node.text, "rational", span)
    if node.kind == "boolean":
        return node.text.lower() == "true"
    op = _spec(node, profile)
    left = _evaluate(node.children[0], profile, bindings, types)
    if op.order == "short-circuit-and" and left is False:
        return False
    if (op.order == "short-circuit-or" and left is True
            or op.order == "short-circuit-implies" and left is False):
        return True
    values = [left]
    for child in node.children[1:]:
        values.append(_evaluate(child, profile, bindings, types))
    try:
        return apply_operator(op, values)
    except OverflowError as error:
        raise _Stop("limit", str(error), span) from None
    except OutsideDomain as error:
        raise _Stop("unsupported", str(error), span) from None
    except ValueError as error:
        raise _Stop("undefined", str(error), span) from None


def resolve(source, *, profile=None, bindings=None):
    """Evaluate source in a named profile. Supply JSON scalar values for names."""
    if type(source) is not str or (profile is not None and type(profile) is not str):
        raise TypeError("supply expression text and an optional profile name")
    bindings = {} if bindings is None else bindings
    if type(bindings) is not dict or any(type(k) is not str or type(v) not in (bool, int, str)
                                         for k, v in bindings.items()):
        raise TypeError("bindings must be a JSON object with Boolean, integer or text values")
    if len(bindings) > 256 or any(len(k) > MAX_SOURCE or (type(v) is str and len(v) > MAX_SOURCE)
                                  or (type(v) is int and v.bit_length() > 8192) for k, v in bindings.items()):
        raise ValueError("binding envelope exceeds the version 1 input limits")
    out = {"schema": SCHEMA, "source": source, "profile": profile, "bindings": dict(bindings)}
    if any(0xD800 <= ord(c) <= 0xDFFF for c in source[:MAX_SOURCE]):
        return {**out, "status": "invalid", "reason": "Expression source must contain Unicode scalars."}
    if profile is None:
        return {**out, **_context_question(source, bindings)}
    if profile not in PROFILES:
        return {**out, "status": "unsupported", "reason": f"Unknown notation profile {profile!r}."}
    try:
        root = parse(source, profile)
        types = {}
        _check(root, None, profile, bindings, types)
        out["operators"] = [
            {"span": [n.start, n.end], "spelling": n.text, "operation": _spec(n, profile).name,
             "fixity": _spec(n, profile).fixity}
            for n in sorted(_operator_nodes(root), key=lambda x: x.start)]
        value = _evaluate(root, profile, bindings, types)
        return {**out, "status": "evaluated", "value": value if type(value) is bool else str(value)}
    except SyntaxIssue as error:
        return {**out, "status": STATUS[error.code], "reason": str(error), "span": list(error.span)}
    except _Stop as stop:
        return {**out, **stop.outcome}


def resolve_closed(construction, *, profile=None, bindings=None, ucns_source_root=None):
    """Read the verified original occurrences of a UCHC closed expression text."""
    from uchc_halving import PROFILE, replay_closed
    root = replay_closed(construction, ucns_source_root=ucns_source_root)
    if root.relation != PROFILE + ":text":
        raise ValueError("supply a closed scalar text construction for the expression")
    reading = resolve("".join(root.recover()), profile=profile, bindings=bindings)
    return {**reading, "construction_receipt": construction["graph"]["root"]}


def replay(record, *, construction=None, ucns_source_root=None):
    """Rebuild a reading and compare its complete typed JSON representation."""
    if type(record) is not dict or record.get("schema") != SCHEMA:
        raise ValueError("unknown operator reading")
    if "source" not in record or "profile" not in record or type(record.get("bindings")) is not dict:
        raise ValueError("incomplete operator reading")
    args = {"profile": record["profile"], "bindings": record["bindings"]}
    if construction is None:
        if "construction_receipt" in record:
            raise ValueError("original closed construction required for replay")
        result = resolve(record["source"], **args)
    else:
        result = resolve_closed(construction, ucns_source_root=ucns_source_root, **args)
    if _json(record) != _json(result):
        raise ValueError("operator reading differs on replay")
    return result


def answer(record, value, *, construction=None, ucns_source_root=None):
    """Apply one answer to a verified pending reading, preserving prior context."""
    verified = replay(record, construction=construction, ucns_source_root=ucns_source_root)
    if verified["status"] != "needs_context":
        raise ValueError("this reading has no pending question")
    field = verified["question"]["field"]
    profile, bindings = verified["profile"], dict(verified["bindings"])
    if field == "profile":
        choices = verified["question"]["choices"]
        if value is True and len(choices) == 1:
            profile = choices[0]
        elif type(value) is str and value:
            profile = value
        else:
            raise ValueError("answer with a notation profile name")
    else:
        bindings[field.removeprefix("bindings.")] = value
    if construction is not None:
        return resolve_closed(construction, profile=profile, bindings=bindings, ucns_source_root=ucns_source_root)
    return resolve(verified["source"], profile=profile, bindings=bindings)
