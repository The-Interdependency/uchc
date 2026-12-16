# ratios: loc_comments=48:10 imports_exports=1:3 calls_definitions=19:3
# === CONTRACTS ===
# id: c17_source_phases
#   given: physical UTF-8 scalar occurrences with LF, CR or CRLF line endings
#   then: normalize line endings, substitute C17 trigraphs and splice only immediately adjacent backslash-newline pairs, retaining physical origins
# === END CONTRACTS ===
"""C17 translation phases 1 and 2 for the selected UTF-8 source convention."""
import re

_TRIGRAPHS = dict(zip("=/'()!<>-", "#\\^[]|{}~", strict=True))
# A trigraph that produces a backslash participates in phase 2. Matching each
# physical edge once prevents later splices from reconsidering an earlier slash.
_EDGES = re.compile(r"(?:\\|\?\?/)(?:\r\n|[\r\n])|\?\?[=/'()!<>-]|\r\n|[\r\n]")


def segments(text: str):
    """Partition physical scalar offsets and identify the C final-line constraints."""
    spans = []
    start = int(text.startswith("\ufeff"))
    if start:
        spans.append(["bom", 0, 1])
    for edge in _EDGES.finditer(text, start):
        lo, hi = edge.span()
        if start < lo:
            spans.append(["copy", start, lo])
        spelling = edge.group()
        if spelling[0] in "\r\n":
            kind = "newline"
        elif spelling[-1] in "\r\n":
            kind = "splice"
        else:
            kind = "trigraph"
        spans.append([kind, lo, hi])
        start = hi
    if start < len(text):
        spans.append(["copy", start, len(text)])
    diagnostics = []
    if spans and spans[-1][0] not in ("bom", "newline"):
        kind, lo, hi = spans[-1]
        if kind == "splice":
            diagnostics.append({"reason": "terminal backslash-newline", "span": [lo, hi]})
        else:
            diagnostics.append({"reason": "missing final newline", "span": [len(text), len(text)]})
    return spans, diagnostics


def project(text: str, spans: list, *, positions: bool = False):
    """Produce logical spelling; opt-in origins index physical scalars, not bytes."""
    pieces = []
    origins = []
    for kind, lo, hi in spans:
        if kind == "copy":
            pieces.append(text[lo:hi])
            if positions:
                origins.extend((i, i + 1) for i in range(lo, hi))
        elif kind in ("newline", "trigraph"):
            pieces.append("\n" if kind == "newline" else _TRIGRAPHS[text[hi - 1]])
            if positions:
                origins.append((lo, hi))
    return "".join(pieces), origins


def require_phase2(view: dict) -> None:
    if view["diagnostics"]:
        issue = view["diagnostics"][0]
        raise ValueError(f"{issue['reason']} at physical scalar span {issue['span']}")
# ratios: loc_comments=48:10 imports_exports=1:3 calls_definitions=19:3
