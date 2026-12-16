# === MODULE_BUILD ===
# id: english_gonol_hyperspace_geometry_candidates
#   module_name: hyperspace_geometry
#   module_kind: candidate
#   summary: Construct ordered definition stars with UCNS origin products.
#   owner: Erin Spencer
#   public_surface: SCHEMA, VERSION, HyperspaceGeometryError, definition_geometry, definition_inner_product, run_hyperspace_geometry_controls
#   internal_surface: ordered native geometry and exact comparisons
#   auth_boundary: none
#   storage_boundary: aggregate receipts only; per-word geometry recomputed on demand
#   network_boundary: none
#   user_data_boundary: none
#   admin_only: false
#   tests: tests.test_hyperspace_geometry
#   rollout: verified English dictionary consumer
#   rollback: remove this module, facade exports, tests, and candidate documentation
#   requires: english_gonol_hyperspace_construct
#   since: 2026-09-21
#   unresolved: contextual sense selection
# === END MODULE_BUILD ===
# === CONTRACTS ===
# id: definition_inner_product_is_constructed_not_statistical
#   given: two definitions rooted at one word
#   then: compare the normalized products in geometric occurrence order
#   class: correctness
# id: hyperspace_geometry_candidates_are_replayable
#   given: identical source records
#   then: replay the inner-product controls
#   class: correctness
# === END CONTRACTS ===
"""Construct ordered definition stars with UCNS origin products."""

from __future__ import annotations

from fractions import Fraction
from . import unicode_construction as halving
import sqlite3
from pathlib import Path
from typing import Any



SCHEMA = "english-gonol.hyperspace-geometry-candidates"
VERSION = "0.2.0"


class HyperspaceGeometryError(ValueError):
    """Raised when a hyperspace geometry candidate fails closed."""


def _open_db(state_dir: Path) -> sqlite3.Connection:
    db_path = Path(state_dir) / "construct.db"
    if not db_path.exists():
        raise HyperspaceGeometryError(f"construct.db not found under {state_dir}")
    return sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)


def definition_geometry(db, definition_id, *, ucns_source_root=None):
    """Return only normalized UCNS geometry. The first closed child is the prime."""
    row = db.execute(
        "SELECT w.surface, d.text FROM definitions d JOIN words w ON w.id=d.origin_word_id "
        "WHERE d.id=?", (definition_id,)).fetchone()
    if row is None:
        raise HyperspaceGeometryError("definition or prime missing")
    prime, text = row
    opts = dict(ucns_source_root=ucns_source_root)
    words = {}

    def word(surface):
        if surface not in words:
            words[surface] = halving.construct_text(surface, **opts)
        return words[surface]

    parts, end = [word(prime)], 0
    for kind, surface, scalar, start, stop in db.execute(
        "SELECT c.kind,w.surface,g.scalar,c.start_offset,c.end_offset "
        "FROM definition_components c LEFT JOIN words w ON c.word_id=w.id "
        "LEFT JOIN characters g ON c.character_id=g.id "
        "WHERE c.definition_id=? ORDER BY c.ordinal", (definition_id,)):
        value = surface if kind == "word" else scalar
        if (kind not in ("word", "character") or start != end or not value
                or not start < stop <= len(text) or text[start:stop] != value):
            raise HyperspaceGeometryError("invalid definition occurrence")
        parts.append(word(value) if kind == "word" else halving.construct_glyph(value, **opts))
        end = stop
    if not end or end != len(text):
        raise HyperspaceGeometryError("incomplete definition")
    return halving.construct_sequence(tuple(parts), **opts).origin_geometry()


def _dot(left, right):
    # Frobenius product with zero extension of each block separately.
    return sum((x * y for a, b in zip(left, right) for r, s in zip(a, b)
                for x, y in zip(r, s)), Fraction())


def definition_inner_product(db, word_id, first, second, *, ucns_source_root=None):
    """Candidate product of common-frame spokes and full intrinsic products.

    The positional alignment is explicit and conveys no semantic score.
    """
    lines = halving._native(ucns_source_root).origin_lines

    def frame(key):
        row = db.execute("SELECT origin_word_id FROM definitions WHERE id=?", (key,)).fetchone()
        if row is None or row[0] != word_id:
            raise HyperspaceGeometryError("definitions must share the given prime")
        g = definition_geometry(db, key, ucns_source_root=ucns_source_root)
        return (*lines.permute(g, lines.orient(g[1])), lines.radial_products(g))

    a = frame(first)
    b = a if first == second else frame(second)
    aa, ab, bb = _dot(a, a), _dot(a, b), _dot(b, b)
    return dict(schema=SCHEMA, version=VERSION, candidate="ordered-origin-and-spoke-products",
                inner_product=str(ab), squared_norm_first=str(aa), squared_norm_second=str(bb),
                squared_distance=str(aa + bb - 2 * ab), orthogonal=ab == 0)


def run_hyperspace_geometry_controls(state_dir, ucns_source_root=None):
    """Report actual comparisons for the first pair, without assuming corpus IDs."""
    db = _open_db(state_dir)
    try:
        row = db.execute("SELECT origin_word_id,MIN(id),MAX(id) FROM definitions "
                         "GROUP BY origin_word_id HAVING COUNT(*)>1 ORDER BY 1 LIMIT 1").fetchone()
        if row is None:
            raise HyperspaceGeometryError("two definitions required")
        w, a, b = row
        opts = dict(ucns_source_root=ucns_source_root)
        return dict(forward=definition_inner_product(db, w, a, b, **opts),
                    reverse=definition_inner_product(db, w, b, a, **opts),
                    self_product=definition_inner_product(db, w, a, a, **opts))
    finally:
        db.close()
