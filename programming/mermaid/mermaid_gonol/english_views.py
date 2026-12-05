"""Project replayed English evidence at half-open Unicode-scalar offsets."""
from os import PathLike

from .drawing import Drawing


PUNCTUATION = "english.punctuation/1"
SENTENCE_RELATIONS = "uchc.english.sentence-relations/1"
ENGLISH_VIEWS = {
    PUNCTUATION: ("occurrence", "relations", "containment"),
    SENTENCE_RELATIONS: ("occurrence", "relations"),
}


class EnglishDrawing:
    def __init__(self, source, direction="TD"):
        self.graph = Drawing(direction)
        self.source = source
        self.spans = {}

    def span(self, bounds):
        start, end = bounds
        key = (start, end)
        if key not in self.spans:
            surface = self.source[start:end]
            if not surface:
                surface = "empty span"
            elif surface.isspace():
                surface = " ".join(f"U+{ord(char):04X}" for char in surface)
            ident = f"s{start}_{end}"
            self.graph.node(ident, surface)
            self.spans[key] = ident
        return self.spans[key]


def _occurrences(source):
    from english_gonol.structural_rules import segment

    drawing = EnglishDrawing(source, "LR")
    previous = None
    for part in segment(source):
        current = drawing.span((part.start, part.end))
        if previous is not None:
            drawing.graph.edge(previous, current, "next")
        previous = current
    if previous is None:
        drawing.graph.node("empty", "Empty source")
    return drawing.graph.render()


def _sentence_relations(record):
    drawing = EnglishDrawing(record["source"])
    graph = drawing.graph
    subject = record["subject"]
    if subject:
        origin = drawing.span((subject["start"], subject["end"]))
    else:
        origin = "reading"
        graph.node(origin, record["reason"])
    for role in ("state", "between", "separates"):
        mention = record[role]
        if mention:
            graph.edge(origin, drawing.span((mention["start"], mention["end"])), role)
    boundary = record["own_boundary"]
    if boundary:
        target = boundary["target"]
        graph.node("boundary", "own boundary")
        graph.edge(origin, "boundary", "own boundary")
        graph.edge("boundary", drawing.span((target["start"], target["end"])), boundary["relation"])
    if record["unresolved"]:
        graph.node("unresolved", "Unresolved")
        for role in record["unresolved"]:
            graph.edge(origin, "unresolved", role.replace("_", " "))
    return graph.render()


def _punctuation_relations(record):
    drawing = EnglishDrawing(record["source"])
    graph = drawing.graph
    if not record["events"]:
        graph.node("empty", "No recorded punctuation events")
    for index, event in enumerate(record["events"]):
        ident = f"e{index}"
        graph.node(ident, event["rule"])
        graph.edge(ident, drawing.span((event["start"], event["end"])), "occurrence")
        for key, fact in event.items():
            if key in ("start", "end", "rule"):
                continue
            if isinstance(fact, list) and len(fact) == 2 and all(type(n) is int for n in fact):
                graph.edge(ident, drawing.span(fact), key)
            elif isinstance(fact, list):
                for position, value in enumerate(fact):
                    if isinstance(value, list):
                        target = drawing.span(value)
                    else:
                        target = f"f{index}_{key}_{position}"
                        graph.node(target, value)
                    graph.edge(ident, target, f"{key} {position + 1}")
            else:
                target = f"f{index}_{key}"
                graph.node(target, "unspecified" if fact is None else fact)
                graph.edge(ident, target, key)
        if event.get("predicate") and event.get("target") and event.get("role"):
            graph.edge(drawing.span(event["predicate"]), drawing.span(event["target"]), event["role"])
    return graph.render()


def _punctuation_containment(record):
    drawing = EnglishDrawing(record["source"])
    graph = drawing.graph
    graph.node("source", "Source")
    # Follow physically paired parentheses, brackets, quotation marks, and dashes.
    # Each stack frame holds the declared interior and the node for that boundary.
    frames = []
    for index, event in enumerate(record["events"]):
        ident = f"e{index}"
        start, end = event["start"], event["end"]
        while frames and frames[-1][1] <= start:
            frames.pop()
        closer = event.get("closer")
        envelope_end = closer[1] if closer is not None else end
        enclosing = next((name for lo, hi, name in reversed(frames)
                          if lo <= start and envelope_end <= hi), "source")
        graph.node(ident, event["rule"])
        graph.edge(enclosing, ident, "contains")
        graph.edge(ident, drawing.span((start, end)), "occurrence")
        for key in ("scope", "sentence", "closer"):
            if key in event:
                graph.edge(ident, drawing.span(event[key]), key)
        if closer is not None and "scope" in event:
            lo, hi = event["scope"]
            # Some events have a clause-wide scope plus interior delimiters. Only
            # enclosures whose named scope lies inside the pair define a parent.
            if end <= lo <= hi <= closer[0]:
                frames.append((lo, hi, ident))
    return graph.render()


def english_view(record, view, *, field=None):
    """Export occurrence order, declared relations, or punctuation containment.

    A field-bound sentence record requires its original verified StructuralField.
    """
    profile = record.get("profile")
    if view not in ENGLISH_VIEWS.get(profile, ()):
        raise ValueError(f"unsupported English view {view!r} for {profile!r}")
    if profile == PUNCTUATION:
        from english_gonol.punctuation import replay_punctuation

        if field is not None:
            raise ValueError("field binding applies only to sentence relation records")
        record = replay_punctuation(record)
    else:
        from english_gonol.sentence_relations import replay

        if isinstance(field, (str, PathLike)):
            from english_gonol.structural_query import StructuralField

            with StructuralField(field) as opened:
                record = replay(record, field=opened)
        else:
            record = replay(record, field=field)
    if view == "occurrence":
        return _occurrences(record["source"])
    if view == "containment":
        return _punctuation_containment(record)
    if profile == PUNCTUATION:
        return _punctuation_relations(record)
    return _sentence_relations(record)
