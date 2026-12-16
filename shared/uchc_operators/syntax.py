# SPDX-License-Identifier: FSL-1.1-ALv2
"""Parse a source expression using its selected operation definitions.

For example, parse("2^3^2", "rational") returns a right-nested power.
Every node addresses its original token with half-open Unicode scalar offsets.
"""

from dataclasses import dataclass
import re

from .operations import PROFILES


MAX_SOURCE = 4096
MAX_TOKENS = 256
MAX_DEPTH = 64
_NUMBER = re.compile(r"(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)")
_BOOLEANS = {"true", "false", "True", "False"}


class SyntaxIssue(ValueError):
    """An expression diagnostic at a specific half-open source span."""

    def __init__(self, code, span, message):
        super().__init__(message)
        self.code = code
        self.span = span


@dataclass(frozen=True, slots=True)
class Node:
    kind: str
    text: str
    start: int
    end: int
    children: tuple["Node", ...] = ()


def _lex(source):
    spellings = {alias for table in PROFILES.values() for alias, _ in table}
    signs = sorted((s for s in spellings if not s.isidentifier()), key=len, reverse=True)
    position = 0
    tokens = []
    while position < len(source):
        start = position
        char = source[start]
        if char.isspace():
            position += 1
            continue
        if len(tokens) >= MAX_TOKENS:
            raise SyntaxIssue("resource_limit", (start, start + 1), "Expression has too many tokens.")
        if char in "()":
            position += 1
            kind = char
        elif match := _NUMBER.match(source, start):
            position = match.end()
            kind = "number"
        elif char.isidentifier():
            position += 1
            while position < len(source) and ("a" + source[position]).isidentifier():
                position += 1
            word = source[start:position]
            if word in spellings:
                kind = "operator"
            elif word in _BOOLEANS:
                kind = "boolean"
            else:
                kind = "name"
        else:
            sign = next((s for s in signs if source.startswith(s, start)), None)
            if sign is None:
                raise SyntaxIssue("unsupported_operator", (start, start + 1), f"Unknown notation {char!r}.")
            position += len(sign)
            kind = "operator"
        tokens.append(Node(kind, source[start:position], start, position))
    tokens.append(Node("end", "", position, position))
    return tokens


class _Parser:
    def __init__(self, tokens, profile):
        self.tokens = tokens
        self.profile = profile
        self.operators = PROFILES[profile]
        self.position = 0

    @property
    def current(self):
        return self.tokens[self.position]

    def issue(self, message, code="invalid_expression"):
        token = self.current
        return SyntaxIssue(code, (token.start, token.end), message)

    def definition(self, token, fixity):
        spec = self.operators.get((token.text, fixity))
        if spec is None:
            if (token.text, "prefix") in self.operators or (token.text, "infix") in self.operators:
                raise self.issue(f"Operator {token.text!r} cannot appear in this position.")
            raise self.issue(f"Operator {token.text!r} is outside the {self.profile} profile.",
                             "unsupported_operator")
        return spec

    def expression(self, minimum=0, depth=1):
        if depth > MAX_DEPTH:
            raise self.issue("Expression nesting exceeds the profile limit.", "resource_limit")
        token = self.current
        if token.kind == "(":
            self.position += 1
            left = self.expression(depth=depth + 1)
            if self.current.kind != ")":
                raise self.issue("Expected a closing parenthesis.")
            self.position += 1
        elif token.kind == "operator":
            spec = self.definition(token, "prefix")
            self.position += 1
            child = self.expression(spec.precedence, depth + 1)
            left = Node("operator", token.text, token.start, token.end, (child,))
        elif token.kind in {"name", "number", "boolean"}:
            left = token
            self.position += 1
        else:
            raise self.issue("Expected an operand.")

        nonassociative_level = None
        while self.current.kind == "operator":
            token = self.current
            spec = self.definition(token, "infix")
            if spec.precedence < minimum:
                break
            if nonassociative_level == spec.precedence:
                raise self.issue("Parenthesize each relation explicitly before combining them.")
            self.position += 1
            next_minimum = spec.precedence + (spec.associativity != "right")
            right = self.expression(next_minimum, depth + 1)
            left = Node("operator", token.text, token.start, token.end, (left, right))
            nonassociative_level = spec.precedence if spec.associativity == "none" else None
        return left


def parse(source, profile):
    """Return the complete expression tree or raise SyntaxIssue with a source span."""
    if not isinstance(source, str):
        raise SyntaxIssue("invalid_expression", (0, 0), "Expression source must be text.")
    if len(source) > MAX_SOURCE:
        raise SyntaxIssue("resource_limit", (MAX_SOURCE, len(source)), "Expression source is too long.")
    if not isinstance(profile, str) or profile not in PROFILES:
        raise SyntaxIssue("unsupported_operator", (0, len(source)), "Unknown expression profile.")
    parser = _Parser(_lex(source), profile)
    root = parser.expression()
    if parser.current.kind != "end":
        raise parser.issue("Unexpected trailing token. Use an explicit operator between operands.")

    pending = [(root, 1)]
    while pending:
        node, depth = pending.pop()
        if depth > MAX_DEPTH:
            raise SyntaxIssue("resource_limit", (node.start, node.end), "Operator tree is too deep.")
        pending.extend((child, depth + 1) for child in node.children)
    return root
