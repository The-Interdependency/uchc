# ratios: loc_comments=200:13 imports_exports=2:1 calls_definitions=94:12
"""Bounded English comma constructions over exact structural-profile occurrences.

Offsets are half-open Unicode scalar positions in the original source. A word's
position and capitalization license a possible reading, not a real-world identity.
Unmatched commas retain alternative definitions for downstream interpretation.
"""
import re

from .punctuation_defs import PARAGRAPH_BREAK, event


# These words select supported construction frames. They are not a name lexicon.
COMMANDS = frozenset("ask bring call carry come cook drink eat feed fetch give go greet help hold hurry invite keep listen look move pass put read run send sit sleep speak stand stay stop take tell thank turn wait walk watch write".split())
TRANSITIVE = frozenset("ask bring call carry cook eat feed fetch greet help invite move send thank watch".split())
KIN = frozenset("grandma grandpa grandmother grandfather mom mum mother dad father sis brother sister aunt uncle".split())
TITLES = frozenset("mr mrs ms dr prof".split())
NOT_NAMES = frozenset("a an the i we he she it you they me us him her them this that these those yesterday today tomorrow now here there however yes no".split())
PRONOUN_OBJECTS = frozenset("me him her us them it".split())
COMPLEMENTS = PRONOUN_OBJECTS | frozenset("here there now still up down in out on inside outside back away along closer".split())
GREETINGS = {("hello",), ("hi",), ("goodbye",), ("goodnight",), ("thanks",), ("good", "morning")}
LIST_VERBS = {"bring", "buy", "carry", "collect", "pack", "take"}
LIST_FINITE = LIST_VERBS | {"brought", "bought", "carried", "collected", "packed", "took",
                           "brings", "buys", "carries", "collects", "packs", "takes"}
STANCE = frozenset("think believe suppose guess imagine expect hope suspect reckon".split())
MODALS = frozenset("should would might must".split())
FOLLOWUP = re.compile(r"\s*;\s*((?:do|does)(?:n['’]t| not)?\s+(?:you|we|they|he|she))\s*\?", re.I)
ALTERNATIVES = ("comma.vocative", "comma.parenthetical", "comma.series", "comma.reporting")


def _span(tokens):
    return [tokens[0].start, tokens[-1].end]


def _lower(part):
    return part.text.casefold().replace("’", "'")


def _name(parts):
    return 0 < len(parts) <= 3 and _lower(parts[-1]) not in TITLES and all(
        part.kind == "word" and _lower(part) not in NOT_NAMES
        and (part.text[0].isupper() or _lower(part) in KIN)
        for part in parts
    )


def _imperative(parts):
    """Remove optional polite and inclusive imperative prefixes."""
    if parts and _lower(parts[0]) == "please":
        parts = parts[1:]
    initial = [_lower(p) for p in parts[:2]]
    if initial[:1] == ["let's"]:
        parts = parts[1:]
    elif initial == ["let", "us"]:
        parts = parts[2:]
    return parts


def _address_frame(parts):
    words = tuple(_lower(p) for p in _imperative(parts))
    if words in GREETINGS:
        return True
    if len(words) == 3 and words[0] == "let" and words[1] in PRONOUN_OBJECTS:
        return words[2] in COMMANDS
    return bool(words and words[0] in COMMANDS and all(w in COMPLEMENTS for w in words[1:]))


def _arguments(tokens):
    verb_parts = _imperative(tokens)
    if len(verb_parts) < 2:
        return []
    verb, tail = verb_parts[0], verb_parts[1:]
    if _lower(verb) == "call" and _lower(tail[0]) == "me" and _name(tail[1:]):
        name = _span(tail[1:])
        return [event("argument.name", *name, scope=_span(tokens), role="name-complement",
                      target=name, named=_span(tail[:1]), predicate=_span([verb]), addressee=None)]
    if _lower(verb) in TRANSITIVE and _name(tail):
        name = _span(tail)
        return [event("argument.object", *name, scope=_span(tokens), role="object", target=name,
                      predicate=[verb.start, verb.end], addressee=None)]
    return []


def _vocative(tokens, commas):
    """Recognize an address on an edge or between parts of a supported command."""
    if len(commas) == 1:
        i, = commas
        left, right = tokens[:i], tokens[i+1:]
        if _address_frame(left) and _name(right):
            name, command = right, left
        elif _name(left) and _address_frame(right):
            name, command = left, right
        else:
            return []
    elif len(commas) == 2:
        i, j = commas
        name = tokens[i+1:j]
        command = tokens[:i] + tokens[j+1:]
        if not (i > 0 and j+1 < len(tokens) and _name(name) and _address_frame(command)):
            return []
    else:
        return []
    marks = [[tokens[i].start, tokens[i].end] for i in commas]
    core = _imperative(command)
    obj = next((p for p in core[1:] if _lower(p) in PRONOUN_OBJECTS), None)
    predicate = None if tuple(_lower(p) for p in core) in GREETINGS else _span(core[:1])
    closer = {"closer": marks[-1]} if len(marks) == 2 else {}
    return [event("comma.vocative", *marks[0], scope=_span(tokens), role="addressee",
                  delimiters=marks, target=_span(name), predicate=predicate,
                  object=_span([obj]) if obj else None, **closer)]


def _parentheticals(text, tokens, commas):
    events = []
    for i, j in zip(commas, commas[1:]):
        if i == 0 or j+1 == len(tokens):
            continue
        aside = tokens[i+1:j]
        words = [_lower(p) for p in aside]
        if not (len(words) in (2, 3) and words[0] in {"i", "we"}
                and words[-1] in STANCE and (len(words) == 2 or words[1] in MODALS)):
            continue
        marks = [[tokens[k].start, tokens[k].end] for k in (i, j)]
        host = [_span(tokens[:i]), _span(tokens[j+1:])]
        events.append(event("comma.parenthetical", *marks[0], scope=_span(aside), role="stance-aside",
                            delimiters=marks, closer=marks[-1], host_segments=host))
        followup = FOLLOWUP.match(text, tokens[-1].end)
        if followup and j == commas[-1] and not PARAGRAPH_BREAK.search(followup.group()):
            antecedent = [aside[-1].start, aside[-1].end]
            events.append(event("ellipsis.question", *followup.span(1), scope=list(followup.span(1)),
                                role="candidate-antecedent", antecedent=antecedent,
                                proposition_segments=host))
    return events


def _series(tokens, commas):
    """Restrict to a sequence of simple items with a final overt conjunction."""
    cuts = [-1, *commas, len(tokens)]
    items = [tokens[i+1:j] for i, j in zip(cuts, cuts[1:])]
    if not all(items):
        return []
    first = [_lower(p) for p in items[0]]
    if first[0] in LIST_VERBS:
        items[0] = items[0][1:]
    elif (len(first) == 3 and first[1] in LIST_FINITE
          and (first[0] in {"i", "we", "you", "he", "she", "they"} or _name(items[0][:1]))):
        items[0] = items[0][2:]
    last = items.pop()
    conjunctions = [i for i, part in enumerate(last) if _lower(part) in {"and", "or"}]
    if len(conjunctions) != 1:
        return []
    join, = conjunctions
    if join:
        items.append(last[:join])
    items.append(last[join+1:])
    if (len(items) < 3 or not all(len(item) == 1 and item[0].kind == "word"
                                  and _lower(item[0]) not in COMMANDS for item in items)):
        return []
    marks = [[tokens[i].start, tokens[i].end] for i in commas]
    return [event("comma.series", *marks[0], scope=_span(tokens), role="series-separator",
                  delimiters=marks, items=[_span(item) for item in items])]


def _reporting(text, boundaries):
    events = []
    for quote in boundaries:
        if quote.get("medium") != "speech" or not quote.get("reporting") or not quote.get("closer"):
            continue
        left, right = quote["scope"]
        reporting = quote["reporting"]
        comma = None
        if reporting[1] < left:
            before = text[reporting[1]:left-1]
            if before.strip() == ",":
                comma = reporting[1] + before.index(",")
        elif reporting[0] >= quote["closer"][1]:
            enclosed = text[left:right].rstrip()
            if enclosed.endswith(","):
                comma = left + len(enclosed) - 1
            else:
                outside = text[quote["closer"][1]:reporting[0]]
                if outside.lstrip().startswith(","):
                    comma = quote["closer"][1] + outside.index(",")
        if comma is not None:
            events.append(event("comma.reporting", comma, comma+1, scope=[left, right],
                                role="reporting-separator", reporting=reporting,
                                delimiters=[[comma, comma+1]]))
    return events


def _unquoted_reporting(tokens, commas):
    """A candidate unquoted turn ending in an overt postposed reporting tag."""
    if len(commas) != 1:
        return []
    i, = commas
    tag = tokens[i+1:]
    if i < 2 or not 2 <= len(tag) <= 4 or _lower(tag[-1]) not in {"said", "asked", "replied"}:
        return []
    speaker = tag[:-1]
    if not _name(speaker):
        return []
    if _lower(tokens[0]) not in COMMANDS | {"i", "we", "you", "he", "she", "they", "what",
                                            "where", "how", "who", "why", "is", "do", "did"}:
        return []
    comma = tokens[i]
    return [event("comma.reporting", comma.start, comma.end, scope=_span(tokens[:i]),
                  role="reporting-separator", reporting=_span(tag[-1:]), speaker=_span(speaker),
                  medium="speech-candidate", addressee=None, delimiters=[_span([comma])])]


def comma_events(text, parts, boundaries):
    """Classify complete local frames; a matched aside stays available for ellipsis."""
    events = _reporting(text, boundaries)
    reporting_marks = {e["start"] for e in events}
    all_commas = [p for p in parts if p.text == ","]
    paragraphs = {m.start() for m in PARAGRAPH_BREAK.finditer(text)}
    tokens = []
    # Isolate lexical runs; punctuation outside the supported comma constructions
    # bounds the run. Single line wraps may occur inside one paragraph.
    for part in (*parts, None):
        if part is not None and (part.kind == "word" or
                                 (part.text == "," and part.start not in reporting_marks)):
            tokens.append(part)
            continue
        if (part is not None and "abbreviation" in part.roles and tokens
                and _lower(tokens[-1]) in TITLES):
            continue
        if part is not None and part.text.isspace() and part.start not in paragraphs:
            continue
        if tokens:
            commas = [i for i, p in enumerate(tokens) if p.text == ","]
            if commas:
                events.extend(_parentheticals(text, tokens, commas) or _vocative(tokens, commas)
                              or _unquoted_reporting(tokens, commas) or _series(tokens, commas))
            elif not ((part is not None and part.text in "0123456789") or
                      (tokens[0].start and text[tokens[0].start-1].isdigit())):
                events.extend(_arguments(tokens))
            tokens = []
    assigned = {a for e in events for a, _ in e.get("delimiters", ())}
    events.extend(event("comma.unresolved", p.start, p.end, role="unresolved",
                        alternatives=list(ALTERNATIVES)) for p in all_commas if p.start not in assigned)
    return events
# ratios: loc_comments=200:13 imports_exports=2:1 calls_definitions=94:12
