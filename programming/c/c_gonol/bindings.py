# ratios: loc_comments=164:9 imports_exports=3:1 calls_definitions=79:15
# === CONTRACTS ===
# id: c17_uint_function_relation
#   given: one admitted C17 function on a target with UINT_MAX == 4294967295
#   then: ordered native closures preserve physical spelling, lexical bindings, reaching writes and unsigned addition
# === END CONTRACTS ===
"""One standalone C17 function, assuming its name is available and UINT_MAX is 2**32-1."""
from dataclasses import dataclass, field
import re

from uchc_halving import archive_key, closed_record, construct_sequence, construct_text


_UINT_MAX = 0xffffffff
_KEYWORDS = frozenset((
    "auto break case char const continue default do double else enum extern float for goto if "
    "inline int long register restrict return short signed sizeof static struct switch typedef "
    "union unsigned void volatile while"
).split())
_NAME = re.compile(r"[a-zA-Z][a-zA-Z0-9_]*")
_LITERAL = re.compile(r"(0|[1-9][0-9]{0,9})[uU]")
# Consume an entire alphanumeric preprocessing number before checking its spelling.
_TOKEN = re.compile(r"[ \t\v\f\n]+|//[^\n]*|/\*.*?\*/|[a-zA-Z_][a-zA-Z0-9_]*|"
                    r"[0-9][a-zA-Z0-9_]*|\+\+|[{}();=+]", re.DOTALL)


@dataclass
class _Local:
    declaration: int
    write: int | None = None
    value: int | None = None


@dataclass
class _Block:
    opening: int
    children: list
    locals: dict = field(default_factory=dict)


class _Function:
    def __init__(self, text, origins, source_id):
        self.source_id = source_id
        self.tokens = []
        self.frames = []
        self.spans = []
        self.pos = 0
        self.blocks = []
        self.events = []
        token_frames = {}
        cursor = 0
        while cursor < len(text):
            match = _TOKEN.match(text, cursor)
            if match is None:
                raise ValueError(f"outside C uint function at physical scalar {origins[cursor][0]}")
            start, cursor = match.span()
            spelling = match.group()
            if spelling[0] in " \t\v\f\n" or spelling.startswith(("//", "/*")):
                continue
            if spelling not in token_frames:
                token_frames[spelling] = construct_text(spelling, source="c17:token:" + spelling)
            frame = token_frames[spelling]
            self.tokens.append("".join(frame.recover()))
            self.frames.append(frame)
            self.spans.append([[lo, hi] for lo, hi in origins[start:cursor]])

    def peek(self):
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def take(self, spelling):
        if self.peek() != spelling:
            raise ValueError(f"C uint function token {self.pos}: expected {spelling}")
        index = self.pos
        self.pos += 1
        return index

    def name(self):
        name = self.peek() or ""
        if not _NAME.fullmatch(name) or name in _KEYWORDS:
            raise ValueError(f"C uint function token {self.pos}: expected an admitted identifier")
        return name, self.take(name)

    def lookup(self, name):
        for block in reversed(self.blocks):
            if name in block.locals:
                return block.locals[name]
        raise ValueError(f"unbound C local: {name}")

    def expression(self):
        value = 0
        reads = []
        while True:
            spelling = self.peek() or ""
            literal = _LITERAL.fullmatch(spelling)
            if literal:
                operand = int(literal[1])
                if operand > _UINT_MAX:
                    raise ValueError("literal exceeds the unsigned int profile")
                self.take(spelling)
            else:
                name, ordinal = self.name()
                local = self.lookup(name)
                if local.write is None:
                    raise ValueError(f"indeterminate value of C local: {name}")
                operand = local.value
                reads.append({"token": ordinal, "declaration": local.declaration, "write": local.write})
            value = (value + operand) & _UINT_MAX
            if self.peek() != "+":
                return value, reads
            self.take("+")

    def close(self, children, kind, start):
        return construct_sequence(tuple(children), source=f"{self.source_id}#{kind}[{start},{self.pos})")

    def statement(self):
        block = self.blocks[-1]
        start = self.pos
        target = None
        if self.peek() == "return":
            self.take("return")
            if len(self.blocks) != 1:
                raise ValueError("requires a final return in the outer block")
            kind = "return"
        else:
            declaring = self.peek() == "unsigned"
            if declaring:
                self.take("unsigned")
                self.take("int")
            name, target = self.name()
            if declaring:
                if name in block.locals:
                    raise ValueError(f"duplicate declaration of C local: {name}")
                # A C object has scope in its own initializer, even when it shadows an outer local.
                local = block.locals[name] = _Local(target)
            else:
                local = self.lookup(name)
            kind = "declare" if declaring else "assign"
            self.take("=")
        value, reads = self.expression()
        self.take(";")
        frame = self.close(self.frames[start:self.pos], kind, start)
        event = {"kind": kind, "scope": block.opening, "tokens": [start, self.pos],
                 "frame": archive_key(frame), "value": value, "reads": reads}
        if target is not None:
            local.write, local.value = target, value
            event.update(target=target, declaration=local.declaration)
        self.events.append(event)
        block.children.append(frame)
        return kind

    def open_block(self):
        opening = self.take("{")
        self.blocks.append(_Block(opening, [self.frames[opening]]))

    def body(self):
        self.open_block()
        returned = False
        while self.blocks:
            if self.peek() == "{":
                self.open_block()
            elif self.peek() == "}":
                block = self.blocks.pop()
                block.children.append(self.frames[self.take("}")])
                frame = self.close(block.children, "block", block.opening)
                if self.blocks:
                    self.blocks[-1].children.append(frame)
                elif returned:
                    return frame
            else:
                returned = self.statement() == "return"
                if returned and self.peek() != "}":
                    raise ValueError("requires a single terminal return")
        raise ValueError("missing terminal return")

    def run(self):
        self.take("unsigned")
        self.take("int")
        name, _ = self.name()
        if name == "main":
            raise ValueError("the C entry point is outside this standalone function profile")
        for spelling in ("(", "void", ")"):
            self.take(spelling)
        children = self.frames[:self.pos]
        children.append(self.body())
        if self.peek() is not None:
            raise ValueError("expected one complete C function")
        root = self.close(children, "function", 0)
        return {"profile": "c17.uint32-function/1", "function": name, "uint_max": _UINT_MAX,
                "token_spans": self.spans, "events": self.events, "closed": closed_record(root),
                "return_value": self.events[-1]["value"]}


def uint_function(text, origins, source_id):
    """Close tokens, statements and lexical blocks against physical source spans."""
    return _Function(text, origins, source_id).run()
# ratios: loc_comments=164:9 imports_exports=3:1 calls_definitions=79:15
