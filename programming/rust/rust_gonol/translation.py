# ratios: loc_comments=51:9 imports_exports=1:2 calls_definitions=23:2
# === CONTRACTS ===
# id: rust2021_source_input
#   given: physical UTF-8 source decoded into Unicode scalars
#   then: BOM, CRLF and shebang processing preserve half-open physical origins
# === END CONTRACTS ===
"""Rust source input through the step immediately before tokenization."""
import re


# Pattern_White_Space, as specified by the Rust Reference.
WHITESPACE = "\t\n\v\f\r \u0085\u200e\u200f\u2028\u2029"
_BLOCK_MARKER = re.compile(r"/\*|\*/")


def trivia_end(text, start):
    """Consume whitespace or one complete ordinary comment; leave doc comments visible."""
    if text[start] in WHITESPACE:
        end = start + 1
        while end < len(text) and text[end] in WHITESPACE:
            end += 1
        return end
    if text.startswith("//", start):
        if text.startswith("//!", start) or (text.startswith("///", start) and not text.startswith("////", start)):
            return start
        newline = text.find("\n", start + 2)
        return len(text) if newline < 0 else newline
    if text.startswith("/*", start):
        if (text.startswith("/*!", start) or
                (text.startswith("/**", start) and text[start + 3:start + 4] not in ("*", "/"))):
            return start
        depth = 1
        for marker in _BLOCK_MARKER.finditer(text, start + 2):
            depth += 1 if marker.group() == "/*" else -1
            if depth == 0:
                return marker.end()
    return start


def translate(text):
    """Retain normalized scalars and [start,end) origins, including discarded spans."""
    cursor = int(text.startswith("\ufeff"))
    bom = [0, 1] if cursor else None
    units = []
    while cursor < len(text):
        start = cursor
        if text.startswith("\r\n", start):
            cursor += 2
            units.append([10, start, cursor])
        else:
            cursor += 1
            units.append([ord(text[start]), start, cursor])
    shebang = None
    if text.startswith("#!", int(bom is not None)):
        normalized = "".join(chr(unit[0]) for unit in units)
        token = 2
        while token < len(normalized):
            next_token = trivia_end(normalized, token)
            if next_token == token:
                break
            token = next_token
        if normalized[token:token + 1] != "[":
            newline = normalized.find("\n")
            end = len(units) if newline == -1 else newline + 1
            shebang = [units[0][1], units[end - 1][2]]
            del units[:end]
    return {"bom_span": bom, "shebang_span": shebang, "units": units}
# ratios: loc_comments=51:9 imports_exports=1:2 calls_definitions=23:2
