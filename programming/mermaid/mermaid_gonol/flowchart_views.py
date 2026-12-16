"""Project replayed Mermaid reading records at node-mention, edge and scope scales."""
from . import replay
from .drawing import Drawing


def _node_label(identifier, node):
    if node["label"] is None:
        return identifier
    return f'{identifier}: {node["label"]}'


def _occurrence_view(model):
    drawing = Drawing("TD")
    mentions = sorted(
        (start, stop, identifier)
        for identifier, node in model["nodes"].items()
        for start, stop in node["mentions"]
    )
    previous = None
    for start, stop, identifier in mentions:
        key = f"M{start}"
        drawing.node(key, f"{identifier} / scalars {start} to {stop} exclusive")
        if previous is not None:
            drawing.edge(previous, key, "next mention")
        previous = key
    if not mentions:
        drawing.node("empty", "No node mentions")
    return drawing.render()


def _relations_view(model):
    drawing = Drawing("TD")
    for identifier, node in sorted(model["nodes"].items()):
        drawing.node("N_" + identifier, _node_label(identifier, node))
    for edge in model["edges"]:
        drawing.edge("N_" + edge["source"], "N_" + edge["target"], edge["label"],
                     reciprocal=edge["direction"] == "<-->")
    if not model["nodes"]:
        drawing.node("empty", "No node relations")
    return drawing.render()


def _scope_key(scope):
    return "diagram" if scope is None else "G_" + scope


def _containment_view(model):
    drawing = Drawing("TD")
    drawing.node("diagram", "Flowchart")
    groups = sorted(model["groups"].items(), key=lambda item: item[1]["span"][0])
    for identifier, group in groups:
        drawing.node(_scope_key(identifier), "Subgraph " + identifier)
        drawing.edge(_scope_key(group["parent"]), _scope_key(identifier), "contains")
    for identifier, node in sorted(model["nodes"].items()):
        key = "N_" + identifier
        drawing.node(key, _node_label(identifier, node))
        drawing.edge(_scope_key(node["scope"]), key, "contains node")
    for edge in model["edges"]:
        start, stop = edge["span"]
        key = f"E{start}"
        direction = "both ways with" if edge["direction"] == "<-->" else "to"
        label = f'{edge["source"]} {direction} {edge["target"]}'
        if edge["label"] is not None:
            label += f': {edge["label"]}'
        drawing.node(key, f"{label} / scalars {start} to {stop} exclusive")
        drawing.edge(_scope_key(edge["scope"]), key, "contains edge")
    return drawing.render()


def flowchart_view(record, view):
    """Render a selected relation after verifying the complete stored construct."""
    views = {"occurrence": _occurrence_view, "relations": _relations_view,
             "containment": _containment_view}
    if view not in views:
        raise ValueError(f"unsupported Mermaid flowchart view: {view}")
    replay(record)
    return views[view](record["relations"])
