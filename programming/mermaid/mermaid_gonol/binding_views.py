"""Display verified events, bindings and source tokens of the Rust u32 evaluator."""
from .drawing import Drawing


PROFILE = "rust-gonol.rust2021-utf8/1"
VIEWS = ("occurrence", "dependencies", "execution-order", "containment")


def _token_labels(text, spans):
    return ["".join(text[start:end] for start, end in parts) for parts in spans]


def _event_label(event):
    start, end = event["tokens"]
    return f"{event['kind']}, tokens {start}..{end}, u32 {event['value']}"


def _dependencies(drawing, events, tokens):
    seen = set()

    def token(index):
        name = f"t{index}"
        if index not in seen:
            drawing.node(name, f"{tokens[index]}, token {index}")
            seen.add(index)
        return name

    for index, event in enumerate(events):
        event_id = f"e{index}"
        drawing.node(event_id, _event_label(event))
        for read in event["reads"]:
            read_id = token(read["token"])
            drawing.edge(token(read["declaration"]), read_id, "declaration")
            drawing.edge(token(read["write"]), read_id, "reaching write")
            drawing.edge(read_id, event_id, "input")
        if "target" in event:
            target = token(event["target"])
            drawing.edge(event_id, target, "writes")
            if event["kind"] == "assign":
                drawing.edge(token(event["declaration"]), target, "assigned binding")


def _containment(drawing, function, tokens):
    drawing.node("function0", function["name"])
    blocks = []
    for index, text in enumerate(tokens):
        if text == "{":
            block_id = f"b{index}"
            drawing.node(block_id, f"block, token {index}")
            drawing.edge(blocks[-1] if blocks else "function0", block_id, "contains")
            blocks.append(block_id)
        elif text == "}":
            blocks.pop()
    for index, event in enumerate(function["events"]):
        event_id = f"e{index}"
        drawing.node(event_id, _event_label(event))
        drawing.edge(f"b{event['scope']}", event_id, "contains")


def binding_view(record, view):
    """Project the owner's replayed Rust token inventory or bounded evaluation."""
    if view not in VIEWS:
        raise ValueError(f"unsupported Rust binding view: {view}")
    from rust_gonol import replay

    text = replay(record).decode("utf-8")
    function = record["u32_function"]
    if function is None or function["profile"] != "rust2021.u32-function/1":
        raise ValueError("Rust view requires the u32 function binding record")
    tokens = _token_labels(text, function["token_spans"])
    events = function["events"]
    drawing = Drawing("TD")
    if view == "dependencies":
        _dependencies(drawing, events, tokens)
    elif view == "containment":
        _containment(drawing, function, tokens)
    elif view == "execution-order":
        for index, event in enumerate(events):
            drawing.node(f"e{index}", _event_label(event))
            if index:
                drawing.edge(f"e{index - 1}", f"e{index}", "next evaluated event")
    else:
        for index, token in enumerate(tokens):
            drawing.node(f"t{index}", f"{token}, token {index}")
            if index:
                drawing.edge(f"t{index - 1}", f"t{index}", "next token")
    return drawing.render()
