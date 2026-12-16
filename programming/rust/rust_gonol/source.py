# ratios: loc_comments=81:10 imports_exports=10:3 calls_definitions=34:5
# === CONTRACTS ===
# id: rust_physical_unicode_replay
#   given: UTF-8 Rust source bytes and a nonempty source identity
#   then: ordered native UCNS glyph occurrences reproduce the exact bytes and every declared relation
# === END CONTRACTS ===
"""Physical Rust source, its Rust input scalars, and optional u32 function bindings."""
from __future__ import annotations

from functools import lru_cache
from hashlib import sha256
from importlib import import_module
import json
from pathlib import Path

from uchc_halving.source_turns import turns, recover

from .translation import translate

PROFILE = "rust-gonol.rust2021-utf8/2"
UCNS_COMMIT = "71bd38aec68d705d8f7b7edfaa3104c5c0191e45"
NATIVE_MODULES = {
    "public_gonol": "2da287ce9691b494fc921d14684a3bf7e0633f3a579ea040e3b6ddbaf0d92f27",
    "scalar_bearing": "e2f31f51676974b1d40379c7ff211926c86d9d6a9f37bd8c36c14dff17215013",
    "unicode_gonol": "5e50049183f6d3388af215b1066e95c264775380b4d06a1035c5c325b58a4c82",
}


@lru_cache(maxsize=1)
def _geometry():
    """Bind source geometry to the exact UCNS implementations used for Rust construction."""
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
    """Construct physical Rust source, optionally requiring the u32 function profile."""
    if not isinstance(data, bytes) or not isinstance(source_id, str) or not source_id:
        raise ValueError("immutable source bytes and a nonempty source_id are required")
    if type(bindings) is not bool:
        raise ValueError("bindings must be a boolean")
    source_id.encode("utf-8")
    text = data.decode("utf-8")
    _geometry()
    translation = translate(text)
    record = {
        "profile": PROFILE,
        "ucns_commit": UCNS_COMMIT,
        "source_id": source_id,
        "input_bytes": len(data),
        "source_sha256": sha256(data).hexdigest(),
        "turns": turns(text),
        "translation": translation,
        "u32_function": None,
    }
    if bindings:
        from .bindings import u32_function
        record["u32_function"] = u32_function(translation["units"], source_id)
    return record


def replay(record: dict, *, original: bytes | None = None) -> bytes:
    """Recover from exact turns and verify the complete construct by rederivation."""
    try:
        if record["profile"] != PROFILE:
            raise ValueError("unsupported Rust construct profile")
        _geometry()
        data = recover(record["turns"])
        if original is not None and (not isinstance(original, bytes) or data != original):
            raise ValueError("construct differs from original source bytes")
        expected = construct(data, source_id=record["source_id"], bindings=record["u32_function"] is not None)
        if _wire(expected) != _wire(record):
            raise ValueError("Rust source construct failed exact replay")
    except (AttributeError, KeyError, TypeError, OverflowError) as exc:
        raise ValueError("invalid Rust construct structure") from exc
    return data


def translated_text(record: dict) -> str:
    """Return the verified Rust pre-tokenization character stream."""
    replay(record)
    return "".join(chr(unit[0]) for unit in record["translation"]["units"])
# ratios: loc_comments=81:10 imports_exports=10:3 calls_definitions=34:5
