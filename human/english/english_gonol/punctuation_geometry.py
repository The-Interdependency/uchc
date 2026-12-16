# ratios: loc_comments=149:9 imports_exports=5:1 calls_definitions=51:6
"""Close source-ordered constituents under the existing UCHC dyadic operation.

A reading licenses the extent of a frame. Its participants are closed once,
then occupy one position in the surrounding frame. All offsets are Unicode
scalar offsets. An ambiguous mark remains a literal occurrence.
"""
from bisect import bisect_left
from collections import defaultdict

import uchc_halving

from . import unicode_construction
from .structural_rules import segment


def _trim(text, left, right):
    while left < right and text[left].isspace():
        left += 1
    while right > left and text[right - 1].isspace():
        right -= 1
    return left, right


def _reported(event, utterance):
    verb = event["reporting"]
    subject = event.get("reporting_subject") or event.get("speaker")
    clause = (min(verb[0], subject[0]), max(verb[1], subject[1])) if subject else verb
    yield clause
    yield utterance
    yield (min(clause[0], utterance[0]), max(clause[1], utterance[1]))


def _frames(text, event, quotes):
    """Yield the source ranges licensed by one recognized occurrence."""
    rule = event["rule"]
    start, end = event["start"], event["end"]
    scope = event.get("scope")
    if rule.endswith(".unresolved") or rule == "ellipsis.question":
        return
    if rule in {"quote.span", "parentheses.aside", "brackets.insertion", "dash.aside",
                "comma.parenthetical"}:
        yield (start, event["closer"][1])
        yield scope
        if rule == "quote.span" and event.get("reporting"):
            yield from _reported(event, (start, event["closer"][1]))
    elif rule == "comma.vocative":
        yield scope
        marks = event["delimiters"]
        # The addressee and the surviving command occupy different child frames.
        if len(marks) == 2:
            yield (marks[0][0], marks[1][1])
        cuts = [scope[0], *(n for mark in marks for n in mark), scope[1]]
        for left, right in zip(cuts[::2], cuts[1::2]):
            yield _trim(text, left, right)
    elif rule in {"argument.name", "argument.object"}:
        yield (event["predicate"][0], event["target"][1])
        if rule == "argument.name":
            yield (event["named"][0], event["target"][1])
    elif rule == "comma.series":
        yield (event["items"][0][0], event["items"][-1][1])
        yield from event["items"]
    elif rule == "comma.reporting":
        quote = quotes.get(tuple(scope))
        if quote is None or quote.get("reporting") != event["reporting"]:
            yield from _reported(event, scope)
        else:
            yield from _reported(quote, (quote["start"], quote["closer"][1]))
    elif rule in {"colon.introduction", "semicolon.link"}:
        yield event["left"]
        yield event["right"]
        if rule == "colon.introduction":
            yield scope
    elif rule in {"colon.numeric", "period.decimal"}:
        left, right = start, end
        while left and text[left - 1].isdecimal():
            left -= 1
        while right < len(text) and text[right].isdecimal():
            right += 1
        yield (left, right)
        yield (left, start)
        yield (end, right)
    elif rule in {"apostrophe.contraction", "hyphen.join"}:
        yield scope
    elif rule == "period.abbreviation":
        left = start
        while left and text[left-1].isalpha():
            left -= 1
        yield (left, end)
    elif rule in {"terminal.period", "terminal.question", "terminal.exclamation"}:
        left, right = event["sentence"]
        yield (left, right)
        yield scope
        yield (scope[0], start)
    elif rule == "terminal.ellipsis":
        yield (start, end)
    elif rule == "dash.interruption":
        yield scope
    else:
        raise ValueError(f"missing punctuation construction for {rule}")


def _nested(scopes):
    """Find compatible extents. Report both operands of every crossing."""
    active, conflicts = [], []
    for left, right in sorted(scopes, key=lambda span: (span[0], -span[1])):
        active = [span for span in active if span[1] > left]
        for span in active:
            if span[1] < right:
                conflicts.append((span, (left, right)))
        active.append((left, right))
    rejected = {span for pair in conflicts for span in pair}
    return scopes - rejected, conflicts


def geometry(reading, *, ucns_source_root=None, legacy=False):
    """Construct one lossless native tree, reporting unresolved attachments."""
    text = reading["source"]
    spans, cuts, pending = set(), {0, len(text)}, []
    for part in segment(text):
        cuts.update((part.start, part.end))
    quotes = {tuple(event["scope"]): event for event in reading["events"]
              if event["rule"] == "quote.span"}
    for event in reading["events"]:
        start, end = event["start"], event["end"]
        if event["rule"] in {"apostrophe.contraction", "hyphen.join"}:
            cuts.update((start, end))
        spans.update(tuple(span) for span in _frames(text, event, quotes) if span and span[0] < span[1])
        if (event["rule"].endswith(".unresolved") or event.get("closure") == "unresolved"
                or event.get("role") == "candidate-antecedent"
                or event["rule"] == "period.abbreviation"):
            pending.append({"rule": event["rule"], "mark": [start, end]})
    spans, conflicts = _nested(spans)
    for left, right in conflicts:
        pending.append({"crossing": [list(left), list(right)]})
    api = uchc_halving if legacy else unicode_construction
    profile = "english.punctuation.geometry/1" if legacy else "english.punctuation.geometry/2"
    result = {"profile": profile, "hmmm": pending, "closed": None}
    if not text:
        return result
    root = (0, len(text))
    spans.add(root)
    children, open_spans = defaultdict(list), []
    ordered = sorted(spans, key=lambda span: (span[0], -span[1]))
    for span in ordered:
        while open_spans and span[0] >= open_spans[-1][1]:
            open_spans.pop()
        if open_spans:
            children[open_spans[-1]].append(span)
        open_spans.append(span)
        cuts.update(span)
    bounds = sorted(cuts)
    opts = {"ucns_source_root": ucns_source_root}
    literals = {}

    def gap(left, right):
        for i in range(bisect_left(bounds, left), bisect_left(bounds, right)):
            surface = text[bounds[i]:bounds[i + 1]]
            if surface not in literals:
                literals[surface] = api.construct_text(surface, **opts)
            yield literals[surface]

    objects = {}
    for span in reversed(ordered):
        members = []
        cursor = span[0]
        for child in children[span]:
            members.extend(gap(cursor, child[0]))
            members.append(objects.pop(child))
            cursor = child[1]
        members.extend(gap(cursor, span[1]))
        objects[span] = api.construct_sequence(tuple(members), **opts)
    result["closed"] = api.closed_record(objects[root], **opts)
    return result
# ratios: loc_comments=149:9 imports_exports=5:1 calls_definitions=51:6
