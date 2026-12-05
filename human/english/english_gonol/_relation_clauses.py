# SPDX-License-Identifier: FSL-1.1-ALv2
# Copyright 2026 Erin Spencer
"""Read affirmative state, position, separation, and boundary clauses from structural tokens."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from .structural_rules import Part


_ARTICLES = {"a", "an", "the", "two"}
_STATES = {"open", "closed"}
_MODIFIERS = set("black blue east green iron north red south steel stone west white wooden yellow".split())
# This bounded vocabulary supplies positive number and non-person evidence for
# pronouns. Other nouns still participate in every ordinary subject/object slot.
_INANIMATE_NOUNS = {
    "building": "buildings", "courtyard": "courtyards", "field": "fields",
    "frame": "frames", "gate": "gates", "latch": "latches", "rim": "rims",
}
_PLURAL_FORMS = frozenset(_INANIMATE_NOUNS.values())
_FUNCTION_WORDS = set("""
    a an the two and or but if unless when while whether that which who whose
    where how what as at before after between by for from in into near of on
    over through to under with without is are am was were be being been has have
    had do does did may might must can could will would shall should not never
    no neither nor only also still possibly perhaps either its their his her
    my your our this those these separate separates marked
""".split())


class _OutsideProfile(Exception):
    """The complete token sequence has no supported reading."""


@dataclass
class _NounPhrase:
    phrase: dict
    head: dict
    state: dict | None
    plural: bool | None


class _Reader:
    def __init__(self, text: str, parts: Sequence[Part]):
        self.text = text
        self.parts = parts
        self.index = 0

    def peek(self, offset=0):
        i = self.index + offset
        return self.parts[i].text.casefold() if i < len(self.parts) else None

    def take(self, *choices):
        token = self.peek()
        if token in choices:
            self.index += 1
            return token
        return None

    def require(self, *choices):
        token = self.take(*choices)
        if token is None:
            raise _OutsideProfile
        return token

    def span(self, first):
        start, end = self.parts[first].start, self.parts[self.index - 1].end
        return {"text": self.text[start:end], "start": start, "end": end}

    def noun_phrase(self, *, subject=False):
        first = self.index
        article = self.require(*_ARTICLES)
        plural = {"a": False, "an": False, "two": True}.get(article)
        if article == "the" and self.take("two"):
            plural = True
        state_index = self.index
        state = self.span(state_index) if subject and self.take(*_STATES) else None
        self.take(*_MODIFIERS)
        head = self.peek()
        if (head is None or self.parts[self.index].kind != "word"
                or head in _FUNCTION_WORDS or head in _STATES or head in _MODIFIERS
                or "'" in head or "’" in head):
            raise _OutsideProfile
        if head in _INANIMATE_NOUNS or head in _PLURAL_FORMS:
            head_is_plural = head in _PLURAL_FORMS
            if plural is not None and plural != head_is_plural:
                raise _OutsideProfile
            plural = head_is_plural
        self.index += 1
        return _NounPhrase(self.span(first), self.span(self.index - 1), state, plural)

    def objects(self):
        first = self.index
        noun = self.noun_phrase()
        coordinated = self.peek() == "and" and self.peek(1) in _ARTICLES
        if coordinated:
            self.require("and")
            self.noun_phrase()
        return self.span(first), coordinated, noun.plural

    def clause(self):
        subject = self.noun_phrase(subject=True)
        between = separates = boundary = None
        state = subject.state
        coordinated = False
        plural_object = None
        singular_inanimate_neighbor = False
        preposition = self.take("between", "near")
        if preposition == "between":
            between, coordinated, plural_object = self.objects()
            if plural_object is False and not coordinated:
                raise _OutsideProfile
        elif preposition == "near":
            neighbor = self.noun_phrase()
            plural_object = neighbor.plural
            # A singular person can also take “their”. Require evidence that
            # rules this out before assigning a plural subject's boundary.
            singular_inanimate_neighbor = neighbor.head["text"].casefold() in _INANIMATE_NOUNS

        verb = self.require("is", "are", "has", "have", "separates", "separate")
        plural = verb in {"are", "have", "separate"}
        if subject.plural is not None and plural != subject.plural:
            raise _OutsideProfile
        if verb in {"separates", "separate"}:
            separates, _, _ = self.objects()
        elif verb in {"has", "have"}:
            for word in ("a", "boundary", "marked", "by"):
                self.require(word)
            boundary = {"relation": "marked-by", "target": self.noun_phrase().phrase}
        else:
            if state is not None:
                raise _OutsideProfile
            self.require(*_STATES)
            state = self.span(self.index - 1)
            if self.index < len(self.parts):
                self.take(",")
                self.require("and")
                if self.take("separate" if plural else "separates"):
                    separates, _, _ = self.objects()
                else:
                    pronoun = self.require("its", "their")
                    self.take("own")
                    self.require("boundary")
                    self.require("is")
                    relation = "is"
                    if self.take("marked"):
                        self.require("by")
                        relation = "marked-by"
                    target = self.noun_phrase().phrase
                    # Preserve the independent state/location even when the
                    # possessive also agrees with a competing antecedent.
                    sole_antecedent = (
                        preposition is None
                        or (not coordinated and not plural and plural_object is True)
                        or (plural and singular_inanimate_neighbor)
                    )
                    if sole_antecedent and (pronoun == "their") == plural:
                        boundary = {"relation": relation, "target": target}
        if self.index != len(self.parts):
            raise _OutsideProfile
        return {"subject": subject.head, "state": state, "between": between,
                "own_boundary": boundary, "separates": separates}


def read_clause(text: str, parts: Sequence[Part]) -> dict | None:
    """Read one complete clause after removal of whitespace and the terminal period."""
    try:
        return _Reader(text, parts).clause()
    except _OutsideProfile:
        return None
