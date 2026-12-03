# ratios: loc_comments=82:10 imports_exports=9:3 calls_definitions=36:5
# === CONTRACTS ===
# id: java_physical_unicode_replay
#   given: UTF-8 Java source bytes and a nonempty source identity
#   then: ordered native UCNS glyph occurrences reproduce the exact bytes and every declared relation
# === END CONTRACTS ===
"""Physical Java source, its JLS input units, and optional integer method bindings."""
from __future__ import annotations

from functools import lru_cache
from hashlib import sha256
from importlib import import_module
import json
from pathlib import Path

from .translation import require_units, translate

PROFILE = "java-gonol.java21-utf8/1"
UCNS_COMMIT = "1edfa593ae9d8c9ad394b5462638bcc717f99fbd"
NATIVE_MODULES = {
    "public_gonol": "2da287ce9691b494fc921d14684a3bf7e0633f3a579ea040e3b6ddbaf0d92f27",
    "scalar_bearing": "7d7ff1e1ddbd4997cdbee4f5f17a7c6fa4b8f3d55e288c97f700f610f32be7ac",
    "unicode_gonol": "5360325a51418835f6a4a3c037253ed79b35b2820073cf080ccda9d52cff0c5c",
}


@lru_cache(maxsize=1)
def _geometry():
    """Bind receipts to the exact UCNS implementations used for Java construction."""
    for name, digest in NATIVE_MODULES.items():
        module = import_module(f"ucns.{name}")
        if sha256(Path(module.__file__).read_bytes()).hexdigest() != digest:
            raise ValueError(f"UCNS module differs from {UCNS_COMMIT}: {name}")
    from ucns import public_gonol, unicode_gonol
    return public_gonol, unicode_gonol


def _wire(record: dict) -> bytes:
    return json.dumps(record, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False).encode("ascii")


def construct(data: bytes, *, source_id: str, bindings: bool = False) -> dict:
    """Construct physical Java source, optionally requiring the integer method profile."""
    if not isinstance(data, bytes) or not isinstance(source_id, str) or not source_id:
        raise ValueError("immutable source bytes and a nonempty source_id are required")
    if type(bindings) is not bool:
        raise ValueError("bindings must be a boolean")
    source_id.encode("utf-8")
    text = data.decode("utf-8")
    public, native = _geometry()
    glyphs = {}
    for char in sorted(set(text)):
        glyph = native.unicode_glyph_gonol(char)
        glyphs[str(glyph.scalar)] = {
            "utf32be": glyph.utf32_be.hex(),
            "utf8": glyph.utf8.hex(),
            "turn": [glyph.turn.numerator, glyph.turn.denominator],
            "receipt": glyph.receipt,
            "public_position": public.public_gonol_position(char),
        }
    translation = translate(text)
    record = {
        "profile": PROFILE,
        "ucns_commit": UCNS_COMMIT,
        "source_id": source_id,
        "input_bytes": len(data),
        "source_sha256": sha256(data).hexdigest(),
        "glyphs": glyphs,
        "occurrences": list(map(ord, text)),
        "translation": translation,
        "int_method": None,
    }
    if bindings:
        from .bindings import int_method
        record["int_method"] = int_method(require_units(translation), source_id)
    record["receipt"] = sha256(_wire(record)).hexdigest()
    return record


def replay(record: dict, *, original: bytes | None = None) -> bytes:
    """Recover from physical diameters and verify the complete construct by rederivation."""
    try:
        if record["profile"] != PROFILE:
            raise ValueError("unsupported Java construct profile")
        table = {key: bytes.fromhex(row["utf32be"]) for key, row in record["glyphs"].items()}
        if any(len(value) != 4 for value in table.values()):
            raise ValueError("invalid UTF-32BE diameter")
        diameters = b"".join(table[str(key)] for key in record["occurrences"])
        data = diameters.decode("utf-32-be").encode("utf-8")
        if original is not None and (not isinstance(original, bytes) or data != original):
            raise ValueError("construct differs from original source bytes")
        expected = construct(data, source_id=record["source_id"], bindings=record["int_method"] is not None)
        if _wire(expected) != _wire(record):
            raise ValueError("Java source construct failed exact replay")
    except (AttributeError, KeyError, TypeError, OverflowError) as exc:
        raise ValueError("invalid Java construct structure") from exc
    return data


def translated_text(record: dict) -> str:
    """Verify and return normalized Java input. Isolated UTF-16 surrogates remain explicit."""
    replay(record)
    units = require_units(record["translation"])
    encoded = b"".join(value.to_bytes(2, "big") for value, _, _ in units)
    return encoded.decode("utf-16-be", errors="surrogatepass")
# ratios: loc_comments=82:10 imports_exports=9:3 calls_definitions=36:5
