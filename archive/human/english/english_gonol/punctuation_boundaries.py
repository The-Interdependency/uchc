# ratios: loc_comments=311:24 imports_exports=5:1 calls_definitions=138:12
"""Recover English delimiter spans and the source units they bound.

Frames retain their contents at their original scalar offsets. Medium is an
additional, local inference from reporting or inscription cues. Unmarked
dialogue and the identity of listeners require other evidence.
"""
from __future__ import annotations

from bisect import bisect_left
from dataclasses import dataclass, field
import re

from .punctuation_defs import PARAGRAPH_BREAK, event


_OPEN = {'"': ('"', 'quote.span', 'quoted'), '“': ('”', 'quote.span', 'quoted'),
         "'": ("'", 'quote.span', 'quoted'), '‘': ('’', 'quote.span', 'quoted'),
         '(': (')', 'parentheses.aside', 'parenthetical'),
         '[': (']', 'brackets.insertion', 'bracketed')}
_CLOSE = {data[0] for data in _OPEN.values()}
_NAME = r"(?:[A-Z][^\W\d_]*(?:['’\-][^\W\d_]+)*(?:\s+[A-Z][^\W\d_]*){0,2}|he|she|they|we|I|you)"
_COORD = r"(?i:\b(?:and|or|nor)\b|&)"
_SUBJECT = r"(?P<speaker>" + _NAME + r"(?:\s*" + _COORD + r"\s*" + _NAME + r")*)"
_COORD_PREFIX = re.compile(_COORD + r"""[^,.;:!?()[\]“”"'‘’]*$""")
_SERIAL_NAME_PREFIX = re.compile(r"\b" + _NAME + r"\s*,\s*$")
_REPORT = r"(?P<verb>said|asked|replied|shouted|whispered|called|answered)"
_BEFORE = re.compile(r"\b" + _SUBJECT + r"\s+(?:[a-z]+ly\s+)?" + _REPORT + r"(?P<sep>\s*[,:]?)\s*$")
_AFTER = re.compile(r"\s*,?\s*" + _SUBJECT + r"\s+(?:[a-z]+ly\s+)?" + _REPORT
                    + r"""(?=\s*(?:$|[,:.;!?“”‘'"]))""")
_NEXT_QUOTE = re.compile(r"""\s*(?P<sep>[,:]?)\s*["'“‘]""")
_NEXT_WORD = re.compile(r'\s+(\S)')
_NONSPACE = re.compile(r'\S')
_DEPENDENT = re.compile(r'\s*(?:although|because|even though|if|unless|when|whenever|while|after|before)\b', re.I)
_WRITING = re.compile(r"\b(written|printed|engraved|inscribed)\s+(?:on|in|across)\b[^.!?:;“”\"]{0,100}:\s*$", re.I)
_SIGN = re.compile(r"\b(?:sign|label|inscription|plaque|notice)\s+(read|said|says|reads)\s*[,:]?\s*$", re.I)
_TAG_QUESTION = re.compile(r"(?:do|does|did|can|will|would|should|could|is|are|was|were|have|has)"
                           r"(?:n['’]t|\s+not)?\s+(?:I|you|he|she|it|we|they)", re.I)
_TERMINALS = {'.': 'terminal.period', '?': 'terminal.question', '!': 'terminal.exclamation'}
_ELISION = re.compile(r"(?:tis|twas|em|cause|til|bout|round|n|\d{2}s?)\b", re.I)
_SINGLE_EDGE = re.compile(r"(?<!\w)[‘’']|[‘’'](?!\w)")
_LOWER_FOLLOWS = re.compile(r"\s+[a-z]")


@dataclass
class _Frame:
    start: int
    kind: str
    opener: str = ''
    end: int = 0
    closed: bool = False
    # Each item is (type, source start, source end).
    marks: list = field(default_factory=list)


def _quote_facts(text, opened, closed):
    left = PARAGRAPH_BREAK.split(text[max(0, opened-180):opened])[-1]
    right = PARAGRAPH_BREAK.split(text[closed+1:closed+181])[0]
    result = dict(medium='unresolved', speaker=None, reporting=None, reporting_subject=None, addressee=None)
    before, after = _BEFORE.search(left), _AFTER.match(right)
    if after:
        following = _NEXT_QUOTE.match(right, after.end())
        if following:
            # Paired reporting commas can bracket a medial tag shared by both
            # fragments: “Well,” Jo said, “I wonder.”
            resumed = following['sep'] == ',' and text[opened+1:closed].rstrip().endswith(',')
            if not resumed:
                after = None
    writing = _WRITING.search(left) or _SIGN.search(left)
    if writing:
        base = opened - len(left)
        result.update(medium='inscription', reporting=[base + n for n in writing.span(1)])
    elif not (before and after and before['speaker'].casefold() != after['speaker'].casefold()):
        match = after or before
        if match and (after or match['verb'] != 'called' or match['sep'].strip()):
            base = closed + 1 if after else opened - len(left)
            result.update(medium='speech', reporting=[base + n for n in match.span('verb')])
            # The profile assigns a single speaker. A reporting verb can be
            # clear even when the subject is joint, disjunctive, or incomplete.
            coordinated = re.search(_COORD, match['speaker'])
            start = match.start('speaker')
            partial = not after and (_COORD_PREFIX.search(left, 0, start) or
                                     (coordinated and _SERIAL_NAME_PREFIX.search(left, 0, start)))
            if not partial:
                subject = [base + n for n in match.span('speaker')]
                result['reporting_subject'] = subject
                if not coordinated:
                    result['speaker'] = list(subject)
    return result, after is not None


def _single_quote_is_lexical(text, start, expecting):
    """Medial apostrophes ordinarily arrive inside an indivisible word part."""
    before = text[start-1:start] if start else ''
    after = text[start+1:start+2]
    if before.isalnum() and after.isalnum():
        return True
    if not before.isalnum() and _ELISION.match(text, start+1):
        if expecting or text[start] == '’':
            return True
        # Unpaired ’99 and 'tis are elisions. A plausible matching closer in
        # this paragraph also permits a quotation beginning with those words.
        next_edge = _SINGLE_EDGE.search(text, start+1)
        if (not next_edge or next_edge.group() != _OPEN[text[start]][0]
                or text[next_edge.start()-1].isspace() or PARAGRAPH_BREAK.search(text, start, next_edge.end())):
            return True
        if (text[start] == "'" and text[next_edge.start()-1].casefold() == 's'
                and _LOWER_FOLLOWS.match(text, next_edge.end())):
            return True
    if expecting and text[start] in {"'", '’'}:
        # In a single-quoted span, distinguish an internal genitive from the
        # actual closer in e.g. ‘the dogs’ bowls are here.’  Without a later
        # closer in the same local context this inference lacks evidence.
        if before.casefold() == 's':
            tail = PARAGRAPH_BREAK.split(text[start+1:start+181], maxsplit=1)[0]
            following = _LOWER_FOLLOWS.match(tail)
            next_mark = _SINGLE_EDGE.search(tail)
            if (following and next_mark and next_mark.group() == text[start]
                    and not tail[next_mark.start()-1].isspace()):
                return True
        return False
    if before.isalnum():
        return True
    return False


def _record_mark(frame, part, text):
    start, end, mark = part.start, part.end, part.text
    if mark == '—' or (mark == '-' and text[start:start+2] == '--'
                        and (start == 0 or text[start-1] != '-') and text[start+2:start+3] != '-'):
        frame.marks.append(('dash', start, end if mark == '—' else end+1))
    elif mark in (':', ';'):
        frame.marks.append((mark, start, end))
    elif 'sentence-close' in part.roles:
        frame.marks.append(('terminal', start, end))
    elif 'ellipsis' in part.roles and (part.group is None or part.group[0] == start):
        frame.marks.append(('ellipsis', start, part.group[1] if part.group else end))


def _frames(text, parts):
    root = _Frame(0, 'outer')
    stack = [root]
    frames, events = [root], []
    breaks = {m.start(): m.end() for m in PARAGRAPH_BREAK.finditer(text)}

    def abandon(at):
        while len(stack) > 1:
            frame = stack.pop()
            frame.end, frame.kind = at, 'unresolved'
            events.append(event('delimiter.unresolved', frame.start-1, frame.start, reason='unmatched-opener'))

    for part in parts:
        start, mark = part.start, part.text
        if start in breaks:
            abandon(start)
            stack[0].end = start
            root = _Frame(breaks[start], 'outer')
            frames.append(root)
            stack[0] = root
            continue
        if part.kind != 'character' or mark.isspace():
            continue
        top = stack[-1]
        expecting = bool(top.opener and mark == _OPEN[top.opener][0])
        if mark in {"'", '’', '‘'} and _single_quote_is_lexical(text, start, expecting):
            continue
        if expecting:
            frame = stack.pop()
            frame.end, frame.closed = start, True
            rule = _OPEN[frame.opener][1]
            facts, edge = {}, 'aside-close'
            if rule == 'quote.span':
                facts, reporting_follows = _quote_facts(text, frame.start-1, start)
                edge = 'edge' if reporting_follows else 'quote-close'
            events.append(event(rule, frame.start-1, frame.start, scope=(frame.start, start),
                                closer=[start, part.end], **facts))
            stack[-1].marks.append((edge, start, part.end))
        elif mark in _OPEN:
            top.marks.append(('edge', start, part.end))
            frame = _Frame(part.end, _OPEN[mark][2], mark)
            stack.append(frame)
            frames.append(frame)
        elif mark in _CLOSE:
            abandon(start)
            events.append(event('delimiter.unresolved', start, part.end, reason='unmatched-closer'))
            stack[-1].marks.append(('edge', start, part.end))
        else:
            _record_mark(top, part, text)
    abandon(len(text))
    stack[0].end = len(text)
    return frames, events


def _unit(text, lo, hi):
    while lo < hi and text[lo].isspace():
        lo += 1
    while hi > lo and text[hi-1].isspace():
        hi -= 1
    return [lo, hi]


def _dash_events(text, frame, marks, lo, hi):
    groups = []
    pending = []
    floor = lo
    for index, (typ, a, b) in enumerate(marks):
        if typ == 'dash':
            pending.append((index, a, b))
        elif typ == 'edge':
            groups.append((floor,a,pending))
            floor, pending = b, []
    groups.append((floor,hi,pending))
    out, pairs = [], []
    for floor, ceiling, dashes in groups:
        if not dashes:
            continue
        if len(dashes) == 2:
            (opening, a, b), (closing, c, d) = dashes
            if (text[floor:a].strip() and text[b:c].strip() and text[d:ceiling].strip()
                    and frame.kind != 'unresolved'):
                out.append(event('dash.aside', a, b, scope=(b,c), closer=[c,d], frame=frame.kind))
                pairs.append((opening, closing))
                continue
        for _, a, b in dashes:
            final = frame.kind == 'quoted' and frame.closed and not text[b:frame.end].strip()
            out.append(event('dash.interruption' if final else 'dash.unresolved', a, b,
                             scope=(floor, b) if final else None, frame=frame.kind))
    return out, pairs


def _clause_events(text, frame_kind, marks, lo, hi, events):
    """Append delimiter readings at this level and locate its final clause."""
    semicolons = [a for mark, a, _ in marks if mark == ';']
    for mark, a, b in marks:
        if mark not in {':', ';'}:
            continue
        i = bisect_left(semicolons, a)
        j = i + (mark == ';')
        left = _unit(text, semicolons[i-1] + 1 if i else lo, a)
        right = _unit(text, b, semicolons[j] if j < len(semicolons) else hi)
        facts = dict(scope=(left[0], right[1]), left=left, right=right, frame=frame_kind)
        if mark == ';':
            use = 'clause-or-list-boundary'
            if left[0] == left[1] or right[0] == right[1] or frame_kind == 'unresolved':
                events.append(event('semicolon.unresolved', a, b, use='unresolved', **facts))
                continue
            elif text[hi:hi+1] == '?' and _TAG_QUESTION.fullmatch(text[right[0]:right[1]]):
                use = 'clause-boundary'
            events.append(event('semicolon.link', a, b, use=use, **facts))
        elif (a > 0 and text[a-1].isdecimal() and text[b:b+1].isdecimal()):
            events.append(event('colon.numeric', a, b, use='numeric-separator', **facts))
        elif (left[0] == left[1] or right[0] == right[1] or text[b:b+1] in ('/', '\\')
              or frame_kind == 'unresolved' or (not text[b:b+1].isspace() and text[b:b+1] not in _OPEN)):
            events.append(event('colon.unresolved', a, b, use='unresolved', **facts))
        else:
            use = 'introduces-quotation' if text[right[0]] in {'“', '"', '‘', "'"} else 'introduces-material'
            events.append(event('colon.introduction', a, b, use=use, **facts))
    for typ,a,b in marks:
        if typ == 'ellipsis':
            events.append(event('terminal.ellipsis', a, b, scope=(lo,hi), frame=frame_kind,
                                closure='unresolved'))
    return semicolons[-1] + 1 if semicolons else lo


def _unit_events(text, frame, marks, lo, hi, events):
    dash_events, pairs = _dash_events(text, frame, marks, lo, hi)
    events.extend(dash_events)
    if pairs:
        host_marks = []
        cursor = 0
        for opening, closing in pairs:
            host_marks.extend(marks[cursor:opening])
            _clause_events(text, 'parenthetical', marks[opening+1:closing],
                           marks[opening][2], marks[closing][1], events)
            cursor = closing + 1
        host_marks.extend(marks[cursor:])
        marks = host_marks
    return _clause_events(text, frame.kind, marks, lo, hi, events)


_ARTICLE = re.compile(r'\b(?:a|an|the|this|that|my|your|his|her|our|their)\s+$', re.I)
_PASSIVE_SUBJECT = re.compile(r'\b(?:it|(?:the|an?)\s+[^\W\d_]+)\s+(?:was|were|is|are)\s+$', re.I)


def _quote_introduces_boundary(text, quote, start):
    """Require an overt reporting or inscription clause at the host's left boundary."""
    opener = quote['start']
    predicate = quote['reporting']
    if predicate is None or predicate[1] > opener:
        return False
    if quote['medium'] == 'speech':
        # The subject can be an overt coordination with no single speaker.
        subject = quote['reporting_subject']
        if subject is None:
            return False
        head = subject[0]
    elif quote['medium'] == 'inscription':
        floor = max(start, opener-180)
        sign = _SIGN.search(text, floor, opener)
        if sign:
            article = _ARTICLE.search(text, floor, sign.start())
            head = article.start() if article else sign.start()
        else:
            subject = _PASSIVE_SUBJECT.search(text, floor, predicate[0])
            if not subject:
                return False
            head = subject.start()
    else:
        return False
    while head > start and text[head-1].isspace():
        head -= 1
    return head == start or (head > start and text[head-1] == ';')


def boundary_events(text, parts):
    """Return definition-linked occurrences with source-relative, half-open spans."""
    frames, events = _frames(text, parts)
    quotes = {e['closer'][0]: e for e in events if e['rule'] == 'quote.span'}
    # Visit enclosed frames first so a containing group can use their actual
    # sentence endings, even through several layers of matched delimiters.
    terminal_edges = set()
    for frame in reversed(frames):
        start = frame.start
        marks = []
        sentence = None
        unit = None
        previous_end = None
        last_terminal = None
        for typ, a, b in frame.marks:
            if typ in {'quote-close', 'aside-close'}:
                opener = marks[-1][1]
                standalone = not _NONSPACE.search(text, start, opener)
                marks.append(('edge', a, b))
                if a not in terminal_edges:
                    continue
                if not standalone:
                    if typ != 'quote-close':
                        continue
                    # A terminal just inside nested quotes is still written at
                    # the end of the containing quotation.
                    if frame.kind == 'quoted':
                        last_terminal = b
                    if not _quote_introduces_boundary(text, quotes[a], start):
                        continue
                last_terminal = b
                following = _NEXT_WORD.match(text, b, frame.end)
                if (following and (following[1].isupper() or following[1] in {'“', '"', '‘', "'"}
                                   or (following[1] in '([' and following.start(1) in terminal_edges))
                        and not _DEPENDENT.match(text, start, a)):
                    _unit_events(text, frame, marks, start, b, events)
                    start, marks = b, []
                continue
            if typ == 'terminal':
                last_terminal = b
                if a != previous_end:
                    last_semicolon = _unit_events(text, frame, marks, start, a, events)
                    sentence = _unit(text, start, b)[0]
                    unit = _unit(text, last_semicolon, b)[0]
                events.append(event(_TERMINALS[text[a]], a, b, scope=(unit, b),
                                    sentence=[sentence, b], frame=frame.kind))
                previous_end = b
                start, marks = b, []
            else:
                marks.append((typ,a,b))
        _unit_events(text, frame, marks, start, frame.end, events)
        if frame.closed and last_terminal is not None and not _NONSPACE.search(text, last_terminal, frame.end):
            terminal_edges.update((frame.start-1, frame.end))
    return events
# ratios: loc_comments=311:24 imports_exports=5:1 calls_definitions=138:12
