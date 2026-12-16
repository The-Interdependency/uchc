# ratios: loc_comments=12:171 imports_exports=3:1 calls_definitions=87:15
# === CONTRACTS ===
# id: java21_local_int_method
#   given: one admitted static int method, normalized Java input units and physical scalar spans
#   then: lexical scope, reaching writes, wrapping int results and ordered native closures replay
# === END CONTRACTS ===
"""Optional Java SE 21 single-class, single-method ordinal construction."""
from dataclasses import dataclass, field
import re

from uchc_halving import archive_key, closed_record, construct_sequence, construct_text


# Java whitespace after line-terminator translation (JLS §3.6).
_TOKEN = re.compile(r"[ \t\n\f]+|//[^\n]*|/\*.*?\*/|[A-Za-z_][A-Za-z_0-9]*|[0-9]+|[{}();=+]", re.DOTALL)
_NAME = re.compile(r"[A-Za-z_][A-Za-z_0-9]*")
# A deliberately restricted ASCII name vocabulary across all three name positions.
_EXCLUDED = frozenset("""
    abstract assert boolean break byte case catch char class const continue default do
    double else enum extends final finally float for goto if implements import instanceof
    int interface long native new package private protected public return short static
    strictfp super switch synchronized this throw throws transient try void volatile while
    _ true false null var record sealed permits yield
""".split())
# A static no-arg method cannot override an inherited instance method of Object.
_OBJECT_METHODS = {"getClass", "hashCode", "clone", "toString", "notify", "notifyAll", "wait", "finalize"}


@dataclass
class _Binding:
    declaration: int
    write: int | None = None
    value: int | None = None


@dataclass
class _Scope:
    start: int
    parts: list
    locals: dict[str, _Binding] = field(default_factory=dict)


class _Method:
    def __init__(self, units, source_id):
        self.source_id = source_id
        self.tokens = []
        self.frames = []
        self.spans = []
        self.cursor = 0
        self.scopes = []
        self.events = []
        frames = {}
        text = "".join(chr(code) for code, _, _ in units)
        pos = 0
        while pos < len(text):
            match = _TOKEN.match(text, pos)
            if match is None:
                raise ValueError(f"outside Java int-method profile at physical scalar {units[pos][1]}")
            start, pos = match.span()
            token = match.group()
            if token[0] in " \t\n\f" or token.startswith(("//", "/*")):
                continue
            if token not in frames:
                frames[token] = construct_text(token, source="java21:token:" + token)
            frame = frames[token]
            self.tokens.append("".join(frame.recover()))
            self.frames.append(frame)
            self.spans.append([[lo, hi] for _, lo, hi in units[start:pos]])

    def peek(self):
        return self.tokens[self.cursor] if self.cursor < len(self.tokens) else None

    def take(self, expected):
        if self.peek() != expected:
            raise ValueError(f"Java int-method token {self.cursor}: expected {expected}")
        self.cursor += 1
        return self.cursor - 1

    def name(self):
        name = self.peek() or ""
        if not _NAME.fullmatch(name) or name in _EXCLUDED:
            raise ValueError(f"Java int-method token {self.cursor}: expected an admitted name")
        return name, self.take(name)

    def lookup(self, name):
        for scope in reversed(self.scopes):
            if name in scope.locals:
                return scope.locals[name]
        return None

    def expression(self):
        value = 0
        reads = []
        while True:
            token = self.peek() or ""
            if token.isascii() and token.isdecimal():
                if len(token) > 10 or (len(token) > 1 and token[0] == "0") or int(token) > 2147483647:
                    raise ValueError("outside Java decimal int literal profile")
                self.take(token)
                operand = int(token)
            else:
                name, ordinal = self.name()
                binding = self.lookup(name)
                if binding is None or binding.write is None:
                    raise ValueError(f"local is unbound or not definitely assigned: {name}")
                operand = binding.value
                reads.append({"token": ordinal, "declaration": binding.declaration, "write": binding.write})
            # Java int addition produces the low 32 bits, interpreted as signed.
            value = (value + operand + 2**31) % 2**32 - 2**31
            if self.peek() != "+":
                return value, reads
            self.take("+")

    def close(self, parts, kind, start):
        return construct_sequence(tuple(parts), source=f"{self.source_id}#{kind}[{start},{self.cursor})")

    def statement(self):
        start = self.cursor
        scope = self.scopes[-1]
        target = None
        if self.peek() == "return":
            self.take("return")
            if len(self.scopes) != 1:
                raise ValueError("requires a final return in the method body")
            kind = "return"
        else:
            declaring = self.peek() == "int"
            if declaring:
                self.take("int")
            name, target = self.name()
            binding = self.lookup(name)
            if declaring:
                if binding is not None:
                    raise ValueError(f"overlapping local declaration: {name}")
                binding = scope.locals[name] = _Binding(target)
            elif binding is None:
                raise ValueError(f"unbound assignment target: {name}")
            kind = "declare" if declaring else "assign"
            self.take("=")
        value, reads = self.expression()
        self.take(";")
        frame = self.close(self.frames[start:self.cursor], kind, start)
        event = {"kind": kind, "scope": scope.start, "tokens": [start, self.cursor],
                 "frame": archive_key(frame), "value": value, "reads": reads}
        if target is not None:
            binding.write, binding.value = target, value
            event.update(target=target, declaration=binding.declaration)
        self.events.append(event)
        scope.parts.append(frame)
        return kind

    def open_block(self):
        opening = self.take("{")
        self.scopes.append(_Scope(opening, [self.frames[opening]]))

    def body(self):
        self.open_block()
        returned = False
        while self.scopes:
            if self.peek() == "}":
                scope = self.scopes.pop()
                scope.parts.append(self.frames[self.take("}")])
                block = self.close(scope.parts, "block", scope.start)
                if self.scopes:
                    self.scopes[-1].parts.append(block)
                elif returned:
                    return block
            elif self.peek() == "{":
                self.open_block()
            else:
                returned = self.statement() == "return"
                if returned and self.peek() != "}":
                    raise ValueError("requires exactly one terminal return")
        raise ValueError("missing terminal return")

    def run(self):
        if self.peek() == "public":
            self.take("public")
        self.take("class")
        class_name, _ = self.name()
        self.take("{")
        method_start = self.cursor
        if self.peek() == "public":
            self.take("public")
        self.take("static")
        self.take("int")
        method_name, _ = self.name()
        if method_name in _OBJECT_METHODS:
            raise ValueError("static method conflicts with an inherited Object method")
        self.take("(")
        self.take(")")
        header = self.frames[method_start:self.cursor]
        method = self.close([*header, self.body()], "method", method_start)
        closing = self.take("}")
        if self.peek() is not None:
            raise ValueError("expected a single complete class")
        root = self.close([*self.frames[:method_start], method, self.frames[closing]], "class", 0)
        return {"profile": "java21.static-int-method/1", "class": class_name, "method": method_name,
                "token_spans": self.spans, "events": self.events, "closed": closed_record(root),
                "return_value": self.events[-1]["value"]}


def int_method(units, source_id):
    """Affix translated token, statement, block, method and class interiors in source order."""
    return _Method(units, source_id).run()
# ratios: loc_comments=12:171 imports_exports=3:1 calls_definitions=87:15
