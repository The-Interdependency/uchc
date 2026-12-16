# ratios: loc_comments=13:181 imports_exports=4:1 calls_definitions=99:15
# === CONTRACTS ===
# id: rust2021_u32_bindings
#   given: a function admitted by the Rust 2021 u32 profile and translated scalar origins
#   then: each read retains its declaration and latest write; u32 results and ordinal closures replay
# === END CONTRACTS ===
"""Source-ordered Rust u32 functions with shadowing and explicit wrapping arithmetic."""
from dataclasses import dataclass, field
import re

from uchc_halving import archive_key, closed_record, construct_sequence, construct_text

from .translation import trivia_end


_TOKEN = re.compile(r"[a-zA-Z_][a-zA-Z_0-9]*|[0-9][a-zA-Z_0-9]*|->|[{}();:.=]")
_NAME = re.compile(r"[a-zA-Z_][a-zA-Z_0-9]*")
_UINT = re.compile(r"([0-9]+)(u32)?")
# Exclude 2021 strict and reserved keywords in this plain-identifier profile.
_KEYWORDS = frozenset("""
    _ as break const continue crate else enum extern false fn for if impl in let loop
    match mod move mut pub ref return self Self static struct super trait true type unsafe
    use where while async await dyn abstract become box do final macro override priv typeof
    unsized virtual yield try
""".split())
_PRELUDE_VARIANTS = {"None", "Some", "Ok", "Err"}
# rustc denies these directional overrides and isolates in comments by default.
_BIDI = frozenset("\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069")


@dataclass
class _Local:
    declaration: int
    write: int
    value: int
    mutable: bool


@dataclass
class _Block:
    start: int
    parts: list
    locals: dict = field(default_factory=dict)


class _Function:
    def __init__(self, units, source_id):
        self.source_id = source_id
        self.function_name = None
        self.tokens = []
        self.frames = []
        self.origins = []
        self.cursor = 0
        self.blocks = []
        self.events = []
        frames = {}
        text = "".join(chr(scalar) for scalar, _, _ in units)
        pos = 0
        while pos < len(text):
            end = trivia_end(text, pos)
            if end != pos:
                if text[pos] == "/" and _BIDI.intersection(text[pos:end]):
                    raise ValueError("directional control in Rust comment")
                pos = end
                continue
            match = _TOKEN.match(text, pos)
            if match is None:
                raise ValueError(f"outside Rust u32 function profile at physical scalar {units[pos][1]}")
            token = match.group()
            if token not in frames:
                frames[token] = construct_text(token, source=f"rust2021:token:{token}")
            frame = frames[token]
            self.frames.append(frame)
            self.tokens.append("".join(frame.recover()))
            self.origins.append([[start, end] for _, start, end in units[pos:match.end()]])
            pos = match.end()

    def peek(self, ahead=0):
        index = self.cursor + ahead
        return self.tokens[index] if index < len(self.tokens) else None

    def take(self, token):
        if self.peek() != token:
            raise ValueError(f"Rust u32 function token {self.cursor}: expected {token}")
        self.cursor += 1
        return self.cursor - 1

    def name(self):
        token = self.peek() or ""
        if not _NAME.fullmatch(token) or token in _KEYWORDS:
            raise ValueError(f"Rust u32 function token {self.cursor}: expected an admitted name")
        return token, self.take(token)

    def lookup(self, name):
        for block in reversed(self.blocks):
            if name in block.locals:
                return block.locals[name]
        raise ValueError(f"unbound Rust local: {name}")

    def atom(self, reads):
        token = self.peek() or ""
        literal = _UINT.fullmatch(token)
        if literal:
            digits = literal[1].lstrip("0") or "0"
            if len(digits) > 10 or int(digits) > 0xffffffff:
                raise ValueError("literal outside Rust u32 range")
            self.take(token)
            return int(digits), bool(literal[2])
        name, index = self.name()
        binding = self.lookup(name)
        reads.append({"token": index, "declaration": binding.declaration, "write": binding.write})
        return binding.value, True

    def expression(self, reads):
        value, typed = self.atom(reads)
        while self.peek() == ".":
            if not typed:
                raise ValueError("wrapping_add receiver requires an explicit u32 type")
            self.take(".")
            self.take("wrapping_add")
            self.take("(")
            argument, _ = self.atom(reads)
            self.take(")")
            value = (value + argument) % (1 << 32)
        return value

    def close(self, parts, kind, start):
        return construct_sequence(tuple(parts), source=f"{self.source_id}#{kind}[{start},{self.cursor})")

    def statement(self):
        block = self.blocks[-1]
        start = self.cursor
        reads = []
        binding = None
        if self.peek() == "let":
            kind = "let"
            self.take("let")
            mutable = self.peek() == "mut"
            if mutable:
                self.take("mut")
            name, target = self.name()
            # Bare patterns resolve to visible constructors before creating bindings.
            # The sole crate function, when homonymous, shadows the prelude import.
            if name in _PRELUDE_VARIANTS and name != self.function_name:
                raise ValueError(f"Rust prelude variant in binding pattern: {name}")
            self.take(":")
            self.take("u32")
            self.take("=")
            value = self.expression(reads)
            self.take(";")
            # A shadowing initializer resolves in the previous environment.
            binding = block.locals[name] = _Local(target, target, value, mutable)
        elif self.peek(1) == "=":
            kind = "assign"
            name, target = self.name()
            binding = self.lookup(name)
            if not binding.mutable:
                raise ValueError(f"assignment to immutable Rust local: {name}")
            self.take("=")
            value = self.expression(reads)
            self.take(";")
            binding.write, binding.value = target, value
        else:
            kind = "tail"
            if len(self.blocks) != 1:
                raise ValueError("inner blocks must contain only unit-valued statements")
            value = self.expression(reads)
            if self.peek() != "}":
                raise ValueError("requires a single final u32 expression")
        frame = self.close(self.frames[start:self.cursor], kind, start)
        event = {"kind": kind, "scope": block.start, "tokens": [start, self.cursor],
                 "frame": archive_key(frame), "reads": reads, "value": value}
        if binding is not None:
            event.update(target=target, declaration=binding.declaration, mutable=binding.mutable)
        self.events.append(event)
        block.parts.append(frame)

    def body(self):
        opening = self.take("{")
        self.blocks.append(_Block(opening, [self.frames[opening]]))
        while self.blocks:
            if self.peek() == "{":
                start = self.take("{")
                self.blocks.append(_Block(start, [self.frames[start]]))
            elif self.peek() == "}":
                block = self.blocks.pop()
                block.parts.append(self.frames[self.take("}")])
                closed = self.close(block.parts, "block", block.start)
                if self.blocks:
                    self.blocks[-1].parts.append(closed)
                else:
                    return closed
            else:
                self.statement()

    def run(self):
        if self.peek() == "pub":
            self.take("pub")
        self.take("fn")
        self.function_name, _ = self.name()
        self.take("(")
        self.take(")")
        self.take("->")
        self.take("u32")
        header = self.frames[:self.cursor]
        body = self.body()
        if self.peek() is not None or not self.events or self.events[-1]["kind"] != "tail":
            raise ValueError("requires one complete Rust function with a final u32 expression")
        function = self.close([*header, body], "fn", 0)
        return {"profile": "rust2021.u32-function/1", "name": self.function_name,
                "token_spans": self.origins, "events": self.events,
                "closed": closed_record(function), "return_value": self.events[-1]["value"]}


def u32_function(units, source_id):
    """Affix tokens, statements, blocks and the function using UCHC ordinal closure."""
    return _Function(units, source_id).run()
# ratios: loc_comments=13:181 imports_exports=4:1 calls_definitions=99:15
