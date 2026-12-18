# ratios: loc_comments=97:5 imports_exports=5:1 calls_definitions=39:5
"""Project verified ordinal frames, their ordered slots, or expanded glyphs."""
import json
import os
import unicodedata

from .drawing import Drawing


PROFILE = "uchc.ordinal-halving/1"
VIEWS = ("occurrence", "affixiation", "containment")
CONFIRM_ABOVE = 4096


def _glyph(character):
    point = f"U+{ord(character):04X}"
    if not character.isprintable() or character.isspace():
        return f"{unicodedata.name(character, 'control')} {point}"
    return f"{character} {point}"


def _occurrence(text, confirm_large):
    count = len(text)
    if count > CONFIRM_ABOVE:
        approved = confirm_large(count) if callable(confirm_large) else confirm_large
        if approved is not True:
            raise ValueError(f"{count} glyph occurrences require confirmation "
                             "(CLI: --yes; Python: confirm_large=True)")
    drawing = Drawing("LR")
    for index, character in enumerate(text):
        drawing.node(f"o{index}", _glyph(character))
        if index:
            drawing.edge(f"o{index-1}", f"o{index}", "next glyph")
    return drawing.render()


def _frames(root, view):
    drawing = Drawing("TD")
    names = {id(root): "f0"}
    pending = [root]
    while pending:
        current = pending.pop()
        frame = names[id(current)]
        kind = current.relation.rsplit(":", 1)[-1]
        prefix = "root " if current is root else ""
        drawing.node(frame, f"{prefix}{kind} frame: {current.identity}")
        previous = None
        for index, part in enumerate(current.participants):
            slot = f"{frame}_p{index}"
            child = getattr(part, "interior", None)
            if child is not None and id(child) not in names:
                names[id(child)] = f"f{len(names)}"
                pending.append(child)
            label = part.bearing if child is not None else _glyph(part.identity)
            drawing.node(slot, f"{index}: {label}")
            if view == "containment":
                drawing.edge(frame, slot, "contains")
                if child is not None:
                    drawing.edge(slot, names[id(child)], "interior")
            else:
                if child is not None:
                    drawing.edge(names[id(child)], slot, "participates")
                if previous is not None:
                    drawing.edge(previous, slot, "next ordinal")
            previous = slot
        if view == "affixiation":
            drawing.edge(previous, frame, "closes frame")
    return drawing.render()


def ordinal_view(record, view, *, confirm_large=False):
    """Read a native CLI envelope with the declared carrier."""
    from english_gonol import unicode_construction, clockwise, widdershins
    import uchc_halving

    if view not in VIEWS:
        raise ValueError(f"unsupported ordinal view: {view}")
    fields = {"geometry", "radii", "recovered"}
    inverse = (uchc_halving.replay_closed if isinstance(record.get("geometry"), dict)
               and "record_version" in record["geometry"] else uchc_halving.recover_geometry)
    if "bearing" in record:
        fields.add("bearing")
        profiles = (unicode_construction, clockwise, widdershins)
        matches = [module for module in profiles if record["bearing"] == module.authority()["bearing"]]
        if len(matches) != 1:
            raise ValueError("unknown bearing profile")
        inverse = matches[0].replay_closed
    if set(record) != fields:
        raise ValueError("native ordinal CLI geometry required")
    frame = inverse(record["geometry"], ucns_source_root=os.environ.get("UCHC_HALVING_UCNS_ROOT"))
    expected = [[r.radius.numerator, r.radius.denominator] for r in frame.rays]
    if json.dumps(expected) != json.dumps(record["radii"], allow_nan=False):
        raise ValueError("ordinal radii differ from geometry")
    text = "".join(frame.recover())
    if text != record["recovered"]:
        raise ValueError("text differs from geometry")
    if view == "occurrence":
        return _occurrence(text, confirm_large)
    return _frames(frame, view)
