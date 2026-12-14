# UCHC: geometry-only research

A glyph is a UCNS origin line. An explicitly supplied word closes its exact
scalar occurrences in order. Its inverse operates on geometric products, not
on saved source text, a parser's reading, or a construction receipt.

`definition_origins(p, R, directions)` places every supplied definition
direction at exactly `R/2` from the defined object's origin `p`. The directions
are unit vectors in a supplied common frame. This implements placement only:
it does not select the directions, discover definitions, or invert a definition
star. This radius applies to glyph definitions as well as word definitions.

`glyph_midpoint(positions)` is the arithmetic mean of all supplied glyph
occurrences in one frame, counting repeats. It is a candidate affixiation input,
not a law for deriving the frame or a replacement for the definition radius.

The existing base-27 numerology figures remain as geometry; the receipt and
command-line layers were removed. UCNS owns the geometric primitives; the
dependency is pinned to the revision containing the origin-line inverse.

There is no punctuation parser, pronunciation inference, conventional compiler,
catalog replay, or receipt-driven fallback in this package. Punctuation may
enter as an exact scalar without acquiring a claimed contextual role. Unknown
relations stay unresolved.

This research branch replaces the active package surface. Earlier material and
immutable releases remain available in Git history and the release archive.
