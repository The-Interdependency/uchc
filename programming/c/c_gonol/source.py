# ratios: loc_comments=85:10 imports_exports=10:3 calls_definitions=37:5
# === CONTRACTS ===
# id: c17_physical_unicode_replay
#   given: UTF-8 C source bytes and a nonempty source identity
#   then: ordered native UCNS glyph occurrences reproduce the exact bytes and every declared relation
# === END CONTRACTS ===
"""Physical C17 source, its UTF-8 phase-2 projection and optional unsigned function."""
from __future__ import annotations

from functools import lru_cache
from hashlib import sha256
from importlib import import_module
import json
from pathlib import Path

from uchc_halving.source_turns import turns, recover

from .translation import project, require_phase2, segments

PROFILE = "c-gonol.c17-utf8/2"
UCNS_COMMIT = "71bd38aec68d705d8f7b7edfaa3104c5c0191e45"
NATIVE_MODULES = {
    "public_gonol": "2da287ce9691b494fc921d14684a3bf7e0633f3a579ea040e3b6ddbaf0d92f27",
    "scalar_bearing": "e2f31f51676974b1d40379c7ff211926c86d9d6a9f37bd8c36c14dff17215013",
    "unicode_gonol": "5e50049183f6d3388af215b1066e95c264775380b4d06a1035c5c325b58a4c82",
}


@lru_cache(maxsize=1)
def _geometry():
    """Bind source geometry to the exact UCNS implementations used for C construction."""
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
    """Construct physical C source, optionally requiring the 32-bit unsigned function profile."""
    if not isinstance(data, bytes) or not isinstance(source_id, str) or not source_id:
        raise ValueError("immutable source bytes and a nonempty source_id are required")
    if type(bindings) is not bool:
        raise ValueError("bindings must be a boolean")
    source_id.encode("utf-8")
    text = data.decode("utf-8")
    _geometry()
    spans, diagnostics = segments(text)
    spelling, origins = project(text, spans, positions=bindings)
    record = {
        "profile": PROFILE,
        "ucns_commit": UCNS_COMMIT,
        "source_id": source_id,
        "input_bytes": len(data),
        "source_sha256": sha256(data).hexdigest(),
        "turns": turns(text),
        "phase2": {"segments": spans, "diagnostics": diagnostics,
                   "sha256": sha256(spelling.encode("utf-8")).hexdigest()},
        "uint_function": None,
    }
    if bindings:
        from .bindings import uint_function
        require_phase2(record["phase2"])
        record["uint_function"] = uint_function(spelling, origins, source_id)
    return record


def replay(record: dict, *, original: bytes | None = None) -> bytes:
    """Recover from exact turns and verify the complete construct by rederivation."""
    try:
        if record["profile"] != PROFILE:
            raise ValueError("unsupported C construct profile")
        _geometry()
        data = recover(record["turns"])
        if original is not None and (not isinstance(original, bytes) or data != original):
            raise ValueError("construct differs from original source bytes")
        expected = construct(data, source_id=record["source_id"], bindings=record["uint_function"] is not None)
        if _wire(expected) != _wire(record):
            raise ValueError("C source construct failed exact replay")
    except (AttributeError, KeyError, TypeError, OverflowError) as exc:
        raise ValueError("invalid C construct structure") from exc
    return data


def phase2_text(record: dict) -> str:
    """Read the verified UTF-8 phase-2 spelling of a properly terminated source file."""
    text = replay(record).decode("utf-8")
    require_phase2(record["phase2"])
    return project(text, record["phase2"]["segments"])[0]
# ratios: loc_comments=85:10 imports_exports=10:3 calls_definitions=37:5
