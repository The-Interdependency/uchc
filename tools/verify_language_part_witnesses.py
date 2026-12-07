"""Replay the catalog's exact UTF-8 source spans using Stack's pinned native readers.

After build_language_parts.py populates the cache, install Stack's hash-locked
integration/uchc/grammar_inventory/reader-requirements.txt on CPython 3.12.
Run with --stack-root PATH --cache-dir DIR. The eight readers compile offline.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

TOOLS = Path(__file__).resolve().parent
# These are the reader files in The-Interdependency/stack at this revision.
STACK_COMMIT = "1a5f433f03b4a603776bb1b5187f4005c4fb7119"
READERS = {
    "alignment": "fd158591ece8e05c6e9c7e53ca91ae5bd973a4d601fb5153669c472ff577130f",
    "inventory": "f1968fcf75af41e8932df2c592b3f170fa93f0b2904294c308faab5ad95eb0d8",
    "sources": "82fe071ed5eb7b8cb65c67cefcb6030fba48f993cdf88b95784d0b4fe044d35a",
    "witnesses": "a996bd16e96aaf7b6bb42ad45183c3acb75da6de9c035594008f8424da98bef4",
}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def native_readers(stack):
    package = stack.resolve() / "integration/uchc/grammar_inventory"
    for name, expected in READERS.items():
        require(sha256((package / (name + ".py")).read_bytes()).hexdigest() == expected,
                f"{name} reader differs from Stack {STACK_COMMIT}")
    sys.path.insert(0, str(stack.resolve()))
    from integration.uchc.grammar_inventory import inventory, sources, witnesses
    require(sources.PINS == json.loads((TOOLS / "language_part_sources.json").read_bytes()),
            "Stack and UCHC use different language pins")
    return inventory.entries, sources.load_grammar, witnesses.parse_source


def verify_use(language, row, grammar, addresses, tree):
    source = row["source"].encode("utf-8")
    start, end = row["span"]
    require(type(start) is int and type(end) is int and 0 <= start < end <= len(source)
            and source[start:end] == row["spelling"].encode("utf-8"), "source byte span differs")
    node = tree.root_node.descendant_for_byte_range(start, end)
    require(node is not None and (node.type, [node.start_byte, node.end_byte])
            == (row["node_type"], row["node_span"])
            and (node.parent.type if node.parent else None) == row["parent_type"],
            "native node or enclosing context differs")
    address = addresses.get(row["address"])
    require(address and address["language"] == language
            and address["production"] == row["production"], "grammar address differs")
    relation = row["relation"]
    if relation == "gap":
        # Unlike an external scanner token, skipped whitespace has no typed leaf.
        # Only claim the physical gap under a declared lexical extra.
        require(row["spelling"] in {" ", "\t", "\n", "\r\n"}
                and address["path"][0] == "extras" and address["kind"] == "PATTERN"
                and any(left.end_byte == start and right.start_byte == end
                        for left, right in zip(node.children, node.children[1:])),
                "source span is not an inter-token whitespace gap")
        return
    require((relation == "prefix" and start == node.start_byte and end < node.end_byte)
            or (relation == "suffix" and start > node.start_byte and end == node.end_byte)
            or (relation == "exact" and (start, end) == (node.start_byte, node.end_byte)),
            "source span is not the declared token edge")
    path = address["path"]
    rule = row["production"]
    if path == ["rules", rule]:
        require(node.type == rule, "native token differs from its grammar rule")
        return
    require(address["kind"] == "ALIAS" and address["attributes"]["named"] is False,
            "unknown source witness grammar address")
    syntax = grammar
    for key in path:
        syntax = syntax[key]
    body = syntax["content"]
    display = syntax["value"]
    parent_rule = node.parent and node.parent.type == rule
    native_alias = node.type == display and parent_rule
    if body["type"] == "PATTERN":
        # The qualified directive, mixed-case and quote patterns use portable
        # character classes. The native node independently fixes the consumed text.
        require(native_alias and relation == "exact" and not body.get("flags")
                and re.fullmatch(body["value"], row["spelling"]), "native pattern alias differs")
        return
    if body["type"] == "SYMBOL" and body["name"] in grammar["rules"]:
        body = grammar["rules"][body["name"]]
    if body["type"] == "SEQ":
        # The native grammar can display a single alias on the whole phrase
        # (Python) or repeat that alias on both constituent tokens (TypeScript).
        require(relation == "exact" and node.type in (display, rule)
                and (native_alias or node.type == rule)
                and all(member["type"] == "STRING" for member in body["members"])
                and [child.text.decode() for child in node.children] ==
                [member["value"] for member in body["members"]], "native phrase constituents differ")
        return
    # An external scanner may display the same alias on two distinct edges.
    require(body["type"] == "SYMBOL" and body in grammar.get("externals", [])
            and native_alias and path[:3] == ["rules", rule, "members"] and len(path) == 4,
            "native token differs from its grammar alias")
    members = grammar["rules"][rule]["members"]
    children = node.parent.children
    require((path[3] == 0 and node == children[0])
            or (path[3] == len(members) - 1 and node == children[-1]),
            "alias is attached to the wrong edge of the production")


def replay(stack, cache):
    entries, load_grammar, parse_source = native_readers(stack)
    fixtures = json.loads((TOOLS / "language_part_witnesses.json").read_bytes())
    require(set(fixtures) == set(json.loads((TOOLS / "language_part_sources.json").read_bytes())),
            "witness languages differ from the source pins")
    counts = {}
    challenges = {
        ("c", "block-comment-suffix"): {"span": [0, 2], "spelling": "/*"},
        ("ruby", "percent-Q-open"): {"address": "ruby/rules/string/members/2"},
        ("python", "inter-token-crlf"): {"span": [6, 7], "spelling": "\n"},
    }
    caught = []
    for language, cases in fixtures.items():
        grammar = load_grammar(language, cache, offline=True)
        addresses = {entry["id"]: entry for entry in entries(language, grammar)}
        trees = {}
        ids = [row["witness"] for row in cases]
        require(ids and len(ids) == len(set(ids)), f"{language}: missing or repeated witness identity")
        for row in cases:
            source = row["source"].encode("utf-8")
            if source not in trees:
                trees[source] = parse_source(language, source, cache, offline=True)
            tree = trees[source]
            verify_use(language, row, grammar, addresses, tree)
            key = language, row["witness"]
            if key in challenges:
                try:
                    verify_use(language, dict(row, **challenges[key]), grammar, addresses, tree)
                except ValueError:
                    caught.append(key)
                else:
                    raise ValueError(f"incorrect lexical witness accepted: {key}")
        counts[language] = len(cases)
    require(set(caught) == set(challenges), "required rejecting source fixtures missing")
    return {"witnesses": counts, "rejected": sorted(caught), "stack_reader_commit": STACK_COMMIT}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stack-root", type=Path, required=True)
    parser.add_argument("--cache-dir", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(replay(args.stack_root, args.cache_dir), sort_keys=True))
