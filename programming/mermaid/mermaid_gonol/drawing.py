"""Serialize a verified view as a static Mermaid flowchart."""
import re

_NODE_ID = re.compile(r"[A-Za-z][A-Za-z0-9_]*\Z")
_RESERVED = {"end", "graph", "flowchart", "subgraph", "direction", "click",
             "style", "class", "classdef", "linkstyle"}


def label_text(value: str) -> str:
    """Display syntax, controls and literal tildes as unambiguous ~HEX~ tokens."""
    if not isinstance(value, str):
        raise TypeError("a Mermaid label must be text")
    pieces = []
    for i, char in enumerate(value):
        if char == " ":
            safe = (0 < i < len(value) - 1 and value[i - 1] != " " and value[i + 1] != " ")
        else:
            safe = char.isalnum() or char in "+.,:'_-/"
        pieces.append(char if safe else f"~{ord(char):04X}~")
    return "".join(pieces)


class Drawing:
    def __init__(self, direction="TD"):
        if direction not in {"TD", "LR"}:
            raise ValueError("unsupported Mermaid layout")
        self.direction = direction
        self._nodes = {}
        self._edges = []

    def node(self, ident, label):
        if not _NODE_ID.fullmatch(ident) or ident.lower() in _RESERVED:
            raise ValueError(f"invalid generated Mermaid ID {ident!r}")
        if ident in self._nodes and self._nodes[ident] != label:
            raise ValueError(f"conflicting labels for {ident}")
        self._nodes[ident] = label

    def edge(self, source, target, label=None, reciprocal=False):
        self._edges.append((source, target, label, reciprocal))

    def render(self):
        lines = [f"flowchart {self.direction}"]
        for ident, label in self._nodes.items():
            lines.append(f'    {ident}["{label_text(label) or "~empty~"}"]')
        for source, target, label, reciprocal in self._edges:
            if source not in self._nodes or target not in self._nodes:
                raise ValueError("edge has undeclared endpoint")
            arrow = "<-->" if reciprocal else "-->"
            if label is not None:
                arrow += f'|{label_text(label) or "~empty~"}|'
            lines.append(f"    {source} {arrow} {target}")
        return "\n".join(lines) + "\n"
