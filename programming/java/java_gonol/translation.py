# ratios: loc_comments=40:10 imports_exports=2:2 calls_definitions=11:2
# === CONTRACTS ===
# id: java_unicode_escape_translation
#   given: the UTF-8-decoded physical source of a Java compilation unit
#   then: JLS 3.3-3.4 UTF-16 units point to physical scalar spans, or the first malformed eligible escape is identified
# === END CONTRACTS ===
"""Java SE 21 JLS 3.3–3.4, from physical Unicode scalars to Java input units."""
from __future__ import annotations

from string import hexdigits


def translate(text: str) -> dict:
    """Return normalized UTF-16 units with zero-based, half-open physical spans."""
    units = []
    cursor = 0
    trailing_slashes = 0
    last_was_escape = False
    last_was_cr = False
    while cursor < len(text):
        start = cursor
        value = ord(text[cursor])
        cursor += 1
        eligible = last_was_escape or trailing_slashes % 2 == 0
        last_was_escape = value == 0x5C and eligible and text.startswith("u", cursor)
        if last_was_escape:
            while cursor < len(text) and text[cursor] == "u":
                cursor += 1
            digits = cursor
            for _ in range(4):
                if cursor == len(text) or text[cursor] not in hexdigits:
                    return {"status": "error", "reason": "malformed Unicode escape",
                            "span": [start, min(cursor + 1, len(text))]}
                cursor += 1
            value = int(text[digits:cursor], 16)
        trailing_slashes = trailing_slashes + 1 if value == 0x5C else 0

        if last_was_cr and value == 0x0A:
            # The LF completes the preceding CR, including mixed escaped/raw pairs.
            units[-1][2] = cursor
        elif value <= 0xFFFF:
            units.append([0x0A if value == 0x0D else value, start, cursor])
        else:
            # Two logical units originate in the same physical supplementary scalar.
            offset = value - 0x10000
            units.append([0xD800 + (offset >> 10), start, cursor])
            units.append([0xDC00 + (offset & 0x3FF), start, cursor])
        last_was_cr = value == 0x0D
    return {"status": "ok", "units": units}


def require_units(translation: dict) -> list:
    """Require a complete logical stream, even when physical replay remains possible."""
    if translation["status"] == "error":
        start, end = translation["span"]
        raise ValueError(f"{translation['reason']} at physical scalar span [{start}, {end})")
    return translation["units"]
# ratios: loc_comments=40:10 imports_exports=2:2 calls_definitions=11:2
