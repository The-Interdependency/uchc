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


def _glyph_count(graph):
    """Count expanded scalar slots exactly, visiting each stored frame once."""
    counts = {}
    for row in graph["nodes"]:
        parts = row["construction"]["participants"]
        counts[row["receipt"]] = sum(
            counts[part["interior"]] if part["kind"] == "closed" else 1 for part in parts
        )
    return counts[graph["root"]]


def _occurrence(graph, count, confirm_large):
    if count > CONFIRM_ABOVE:
        approved = confirm_large(count) if callable(confirm_large) else confirm_large
        if approved is not True:
            raise ValueError(f"{count} glyph occurrences require confirmation "
                             "(CLI: --yes; Python: confirm_large=True)")
    by_receipt = {row["receipt"]: row["construction"]["participants"] for row in graph["nodes"]}
    root = graph["root"]
    drawing = Drawing("LR")
    frames = [(enumerate(by_receipt[root]), "o")]
    previous = None
    while frames:
        frame, parent = frames[-1]
        entry = next(frame, None)
        if entry is None:
            frames.pop()
            continue
        index, part = entry
        slot = f"{parent}_{index}"
        if part["kind"] == "closed":
            frames.append((enumerate(by_receipt[part["interior"]]), slot))
            continue
        drawing.node(slot, _glyph(part["identity"]))
        if previous is not None:
            drawing.edge(previous, slot, "next glyph")
        previous = slot
    return drawing.render()


def _frames(graph, view, profile):
    drawing = Drawing("TD")
    frames = {row["receipt"]: f"f{index}" for index, row in enumerate(graph["nodes"])}
    for row in graph["nodes"]:
        frame = frames[row["receipt"]]
        construction = row["construction"]
        kind = construction["relation"].removeprefix(profile + ":")
        root = "root " if row["receipt"] == graph["root"] else ""
        drawing.node(frame, f"{root}{kind} frame: {construction['identity']}")
        previous = None
        for index, part in enumerate(construction["participants"]):
            slot = f"{frame}_p{index}"
            closed = part["kind"] == "closed"
            label = part["bearing"] if closed else _glyph(part["identity"])
            drawing.node(slot, f"{index}: {label}")
            if view == "containment":
                drawing.edge(frame, slot, "contains")
                if closed:
                    drawing.edge(slot, frames[part["interior"]], "interior")
            else:
                if closed:
                    drawing.edge(frames[part["interior"]], slot, "participates")
                if previous is not None:
                    drawing.edge(previous, slot, "next ordinal")
            previous = slot
        if view == "affixiation":
            drawing.edge(previous, frame, "closes frame")
    return drawing.render()


def ordinal_view(record, view, *, confirm_large=False):
    """Replay the owning UCHC format before reading any view-bearing fields."""
    from english_gonol.unicode_construction import closed_record, replay_closed

    if view not in VIEWS:
        raise ValueError(f"unsupported ordinal view: {view}")
    options = {"ucns_source_root": os.environ.get("UCHC_HALVING_UCNS_ROOT")}
    envelope = None
    if "closed" in record:
        if set(record) != {"closed", "radii", "recovered"} or type(record["recovered"]) is not str:
            raise ValueError("invalid uchc-halving CLI envelope")
        envelope, record = record, record["closed"]
    frame = replay_closed(record, **options)
    # Native replay admits reordered nodes. Render its child-first graph so
    # the occurrence count and frame labels never depend on wire order.
    graph = closed_record(frame, **options)["graph"]
    if envelope is not None:
        expected = [[r.radius.numerator, r.radius.denominator] for r in frame.rays]
        if json.dumps(expected) != json.dumps(envelope["radii"], allow_nan=False):
            raise ValueError("uchc-halving CLI radii differ from replay")
        text = envelope["recovered"]
        if _glyph_count(graph) != len(text) or "".join(frame.recover()) != text:
            raise ValueError("uchc-halving CLI recovered text differs from replay")
    if view == "occurrence":
        return _occurrence(graph, _glyph_count(graph), confirm_large)
    return _frames(graph, view, record["profile"])
# ratios: loc_comments=97:5 imports_exports=5:1 calls_definitions=39:5
