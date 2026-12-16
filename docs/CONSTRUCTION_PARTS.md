# Construct and recover physical input

Install this candidate with `python -m pip install '.[construction]'`. The
extra installs the pinned UCNS native glyph and ordinal geometry. The physical
API works without a grammar checkout, parser or network access after installation.

| Part | Operation | What replay recovers |
| --- | --- | --- |
| Language void | `LanguageVoid(language)` | 1,112,064 possible scalar addresses, including U+0000 and SPACE |
| Language glyph | `void[char]` | The language/scalar pair, shared scalar bearing and unit-radius potential placement |
| Physical page | `void.page(text)` or `page.enter(char)` | Every entered scalar in order, including repeated glyphs and literal whitespace, and the corresponding selected slots |
| Spelling | `spelling_slots(language, text)` | An ordered sequence of language/scalar slots; it can be constructed before a character is entered |

The qualified language names are `c`, `cpp`, `fortran`, `java`, `python`,
`ruby`, `rust` and `typescript`. Their glyphs share UCNS scalar bearings.
Each pair has its own language-scoped identity. Literal U+0020 advances the
page's `word_start` offset. Empty input records a void with zero occurrences.

```python
from uchc_construction import (
    LanguageVoid, recover_glyph, recover_spelling_slots, spelling_slots,
)
from uchc_halving import closed_record, replay_closed

void = LanguageVoid("python")
page = void.page()
assert page.graph is None
assert recover_glyph(void.describe("d")).language == "python"
spelling = spelling_slots("python", "def")
assert recover_spelling_slots("python", replay_closed(closed_record(spelling))) == "def"

for scalar in "def f":
    page = page.enter(scalar)
restored = void.replay(page.record())
assert restored.text == "def f"
assert restored.word_start == 4
```

Version 3 uses relative directions and dyadic radii. Local offsets share
geometric interiors within the transport array. They have no identity outside
that array. Language names and scalar values are recovered from their turns.
A foreign slot or a slot order that disagrees with the physical text fails replay.

**hmmm** — Grammar assigns roles such as Python’s function introducer to
constructed spellings. The empty physical page, the declared spelling and the
entered characters each have their own representation.

## Ordered typed trees

`uchc_construction.ordered_tree.close_tree(tree, profile)` closes a nested
tuple of Unicode strings, booleans and unsigned 64-bit integers, including an
empty tuple. `recover_tree(record, profile)` reopens the typed tree and
checks the unit radii, tuple markers and caller's profile. The geometry
distinguishes `(True, 1)` from `(1, True)`. To check which was intended,
compare the recovered value with an independent original using `tree_bytes`.

## JSON records

`uchc_construction.records.encode_record(record)` closes an object of nested
objects, arrays, strings, booleans, nulls and finite JSON numbers.
`decode_record(closed)` replays the native graph and recovers its value.
Object keys have canonical order. Array order, repeated members, integer and
floating representations, and distinct Unicode spellings survive recovery.
