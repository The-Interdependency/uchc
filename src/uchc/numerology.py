# SPDX-License-Identifier: FSL-1.1-ALv2
"""English numerology geometry on the existing 27-bearing carrier."""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from string import ascii_lowercase, ascii_uppercase

from ucns import attachment_stack, ordinal_affixiation
from ucns.attachment_stack import Ray
from ucns.ordinal_affixiation import Carrier

PROFILE = "uchc.english-numerology/1"
FRONT = " " + ascii_lowercase
BACK = "0" + ascii_uppercase


@dataclass(frozen=True, slots=True)
class Atom:
    """An integer or a face-specific glyph at an exact bearing and radius."""

    kind: str
    value: int | str
    face: str | None
    bearing: int
    ray: Ray




@dataclass(frozen=True, slots=True)
class Figure:
    """A closed walk over a single equidistant field of letter gonols."""

    kind: str
    family: int
    face: str
    stride: int
    letters: tuple[Atom, ...]
    carrier: Carrier

    @property
    def radius(self) -> Fraction:
        return self.letters[0].ray.radius

    def distance(self, left: str, right: str) -> Fraction:
        """Intrinsic distance between two member glyphs on the figure's face."""
        members = {atom.value: FRONT[atom.bearing] for atom in self.letters}
        if left not in members or right not in members:
            raise ValueError("both glyphs must be members of this figure")
        return self.carrier.initial_distance(members[left], members[right], self.radius)




class Numerology:
    """Construct atoms and figures at a positive exact outer radius."""

    def __init__(self, radius: int | Fraction = 1):
        self._geometry = attachment_stack
        self.carrier = ordinal_affixiation.Carrier(tuple(FRONT), PROFILE)
        self.radius = self._geometry.Ray(radius, self._geometry.Direction()).radius

    def _atom(self, kind, value, face, bearing, radius):
        heading = self._geometry.Direction(self.carrier.turn(FRONT[bearing]))
        return Atom(kind, value, face, bearing, self._geometry.Ray(radius, heading))

    def number(self, value: int) -> Atom:
        """Keep the full signed integer identity at its residue bearing."""
        if type(value) is not int:
            raise ValueError("number requires an integer")
        return self._atom("number", value, None, value % len(FRONT), self.radius)

    def letter(self, glyph: str) -> Atom:
        """Admit one of the 54 glyphs, including front SPACE and back digit 0."""
        return self._letter_at(glyph, self.radius)

    def _letter_at(self, glyph: str, radius: Fraction) -> Atom:
        if isinstance(glyph, str) and len(glyph) == 1:
            if glyph in FRONT:
                return self._atom("letter", glyph, "front", FRONT.index(glyph), radius)
            if glyph in BACK:
                return self._atom("letter", glyph, "back", BACK.index(glyph), radius)
        raise ValueError("letter requires an English numerology glyph")

    def letter_trios(self, glyphs: str) -> tuple[tuple[Atom, ...], ...]:
        """An explicit letter sequence halves between trios, including a final partial trio."""
        if not isinstance(glyphs, str):
            raise ValueError("letter trios require a glyph string")
        radius = self.radius
        groups = []
        for start in range(0, len(glyphs), 3):
            groups.append(tuple(self._letter_at(glyph, radius) for glyph in glyphs[start:start + 3]))
            radius /= 2
        return tuple(groups)

    def _figure(self, kind, family, start, stride, points, face, radius):
        if face not in ("front", "back"):
            raise ValueError("face must be front or back")
        alphabet = FRONT if face == "front" else BACK
        letters = tuple(self._letter_at(alphabet[(start + i * stride) % len(alphabet)], radius)
                        for i in range(points))
        return Figure(kind, family, face, stride, letters, self.carrier)

    def triangle(self, group: int, *, face: str = "front") -> Figure:
        """Group 1 starts at a. Group 9 starts at the SPACE / 0 bearing."""
        if type(group) is not int or not 1 <= group <= 9:
            raise ValueError("triangle group must be an integer from 1 to 9")
        return self._figure("triangle", group, group % 9, 9, 3, face, self.radius)

    def star(self, points: int, family: int = 0, *, face: str = "front") -> Figure:
        """Nine-point families start at bearings 0, 1, 2. The 27-point star starts at 0."""
        if type(points) is not int or points not in (9, 27):
            raise ValueError("star requires 9 or 27 points")
        if type(family) is not int or not 0 <= family < 27 // points:
            raise ValueError("nine-point families are 0, 1, 2; the 27-point family is 0")
        stride = 12 if points == 9 else 13
        return self._figure("star", family, family, stride, points, face, self.radius / 2)
