# ratios: loc_comments=34:4 imports_exports=6:1 calls_definitions=12:1
"""Render a selected view after replay through the record's owning profile."""
from english_gonol.unicode_construction import PROFILE as ENGLISH_ORDINAL

from . import PROFILE as FLOWCHART
from .binding_views import PROFILE as RUST, VIEWS as RUST_VIEWS, binding_view
from .english_views import ENGLISH_VIEWS, SENTENCE_RELATIONS, english_view
from .flowchart_views import flowchart_view
from .ordinal_views import PROFILE as ORDINAL, VIEWS as ORDINAL_VIEWS, ordinal_view

VIEWS = {
    FLOWCHART: ("occurrence", "relations", "containment"),
    ORDINAL: ORDINAL_VIEWS,
    ENGLISH_ORDINAL: ORDINAL_VIEWS,
    RUST: RUST_VIEWS,
    **ENGLISH_VIEWS,
}


def export_mermaid(record, view, *, field=None, confirm_large=False):
    """Return a replayed flowchart. For large ordinal expansions, pass True or a
    confirmation function accepting the exact glyph count and returning True.
    """
    if not isinstance(record, dict):
        raise ValueError("a named UCHC record or ordinal CLI envelope is required")
    profile = record.get("profile")
    if profile is None and isinstance(record.get("closed"), dict):
        if record["closed"].get("profile") in (ORDINAL, ENGLISH_ORDINAL):
            profile = record["closed"]["profile"]
    if not isinstance(profile, str) or profile not in VIEWS:
        raise ValueError(f"unsupported UCHC profile {profile!r}")
    if view == "occurrence-order":
        view = "occurrence"
    if view not in VIEWS[profile]:
        raise ValueError(f"{profile} supports views {', '.join(VIEWS[profile])}")
    if field is not None and profile != SENTENCE_RELATIONS:
        raise ValueError("field input is only supported for sentence relations")
    if profile in ENGLISH_VIEWS:
        return english_view(record, view, field=field)
    if profile in (ORDINAL, ENGLISH_ORDINAL):
        return ordinal_view(record, view, confirm_large=confirm_large)
    adapter = {FLOWCHART: flowchart_view, RUST: binding_view}[profile]
    return adapter(record, view)
# ratios: loc_comments=34:4 imports_exports=6:1 calls_definitions=12:1
