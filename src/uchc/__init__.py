# SPDX-License-Identifier: FSL-1.1-ALv2
"""UCHC geometry. UCNS owns the marked-line construction and inverse."""

from ucns.origin_lines import close, glyph, observe, sequence as word

from .placement import definition_origins, glyph_midpoint

__all__ = ["close", "definition_origins", "glyph", "glyph_midpoint", "observe", "word"]
