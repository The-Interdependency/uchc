# Language parts

Install the a13 candidate with `python -m pip install '.[construction]'` from
this checkout. To list spellings, use `uchc-parts rust`. To inspect a spelling,
pass it literally. Quotes keep spaces and shell operators intact.

```sh
uchc-parts java return
uchc-parts typescript '=>' --record
uchc-parts cpp '++'
uchc-parts ruby '%q'
uchc-parts fortran --declarations
```

The package includes the catalog, root identities and XZ-compressed native
graph interiors for each language. Lookup and replay work offline. Each language keeps its own glyph identities. A repeated glyph
occupies two
places in C++'s `++` and appears in both the prefix and postfix grammar uses.
In C, the `#` inside the `#include` spelling has its own reusable glyph object.
The physical spelling, its individual glyphs and its source-qualified uses can
each be queried.

```python
from uchc_construction.parts import language_parts
from uchc_halving import replay_closed

part = language_parts("cpp").lookup("++")
assert part.construct().receipt == replay_closed(part.record()).receipt == part.root
assert [slot.interior.participants[1].identity for slot in part.construct().participants] == ["+", "+"]
assert len({use["address"] for use in part.uses}) >= 2

c = language_parts("c")
assert c.lookup("#include").construct().participants[0].interior.receipt == c.glyph("#").root
typescript = language_parts("typescript")
assert typescript.lookup("=>").construct().receipt == typescript.lookup("=>").root
```

## Coverage

| Language | Archived spellings | Participating glyphs | Token, alias and scanner declarations |
| --- | ---: | ---: | ---: |
| C | 186 | 74 | 54 |
| C++ | 244 | 77 | 64 |
| Fortran | 263 | 56 | 465 |
| Java | 142 | 63 | 39 |
| Python | 108 | 62 | 41 |
| Ruby | 138 | 69 | 92 |
| Rust | 140 | 65 | 38 |
| TypeScript | 170 | 66 | 52 |
| **Total** | **1,391** | **532** | **845** |

Counts are language-qualified. Across languages the catalog contains 642
different physical spellings and 89 different Unicode scalars. The declarations
comprise 410 pattern families, 96 token expressions, 262 anonymous aliases
and 77 scanner declarations. The physical spellings have 3,626 literal uses,
441 exact pattern-representative uses and 102 verified source witnesses.

The physical inventory includes literal strings from eight pinned Tree-sitter
language definitions, exact pattern representatives where the character choices
can be proven, and independently observed source spellings. Anonymous grammar
aliases have separate declaration records. An alias spelling enters the physical
inventory when there is independent evidence for its actual source bytes.
Every use carries its source kind. An alias can name several physical spellings.
A source witness identifies the supplied source and the location in which the
parser observed the spelling. The catalog keeps separate source addresses when a
single spelling participates in multiple grammar productions.

`catalog.families` returns pattern expressions and composite token descriptions.
For a finite product of character positions, `choices` preserves the actual
alternatives for each position. Fortran’s case-insensitive `program`, for example,
represents 128 case combinations. `catalog.externals` records the scanner’s
symbol identities or literal terminals at their declared ordinals. The `catalog.glyphs` collection contains the archived scalar
slots actually used by the physical spellings. Each declaration
also has a typed native record available through `catalog.declarations`.
Ruby’s scanner delimiters and
Python’s virtual indentation event can therefore be referenced before any code
is entered. A literal identifier spelled `_indent` can still be entered on a
physical page.

## Enter a spelling of your own

To construct a user-defined identifier, pass its literal text to the physical
API. To verify a spelling against a finite case family, use that declaration’s
`construct_member`. Both calls preserve the exact entered scalars.

```python
from uchc_construction import recover_spelling_slots, spelling_slots

identifier = spelling_slots("java", "myCount")
assert recover_spelling_slots("java", identifier) == "myCount"

fortran = language_parts("fortran")
program, = [item for item in fortran.declarations
            if item.kind == "pattern" and item.definition.get("representative") == "program"]
mixed = program.construct_member("PrOgRaM")
assert recover_spelling_slots("fortran", mixed) == "PrOgRaM"
assert mixed.receipt != fortran.lookup("program").root
```

The lookup table enumerates archived complete spellings. Constructing a new
spelling supplies an ordered UCHC object for downstream language admission.

## Rebuild

Build from a checkout with `uchc[construction]` and its pinned UCNS dependency
installed. The first command verifies upstream grammar, generated parser,
scanner, header and license sources by digest. The second recomputes every
closed object and compares the complete archived graph bytes.

```sh
python tools/build_language_parts.py --cache-dir /tmp/uchc-part-inputs --check
python tools/pack_language_graphs.py --check
```

Supply `--offline` to the first command to use an existing verified cache. The
[package workflow](../.github/workflows/package-completeness.yml) exercises the
installed wheel and source archive independently. [Source pins](../tools/language_part_sources.json) ·
[Source witnesses](../tools/language_part_witnesses.json) ·
[Catalog roots and counts](../shared/uchc_construction/data/catalog.json)

**hmmm** — A pattern or scanner declaration can admit an open-ended set of
source spellings. Scope here is the pinned inventory and its recorded witnesses.
A grammar supplies the role of a particular entered occurrence.
