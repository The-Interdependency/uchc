# Ordinal radius-halving

## Default English gonol

**frequency even distribution from the corpus selected**

Profile `english.frequency-even.ewt-gum-written-235/1`

| Selected corpus | Sentence or fragment records | Character occurrences |
| --- | ---: | ---: |
| [English Web Treebank (EWT)](https://github.com/UniversalDependencies/UD_English-EWT/tree/491be069d36e378f67c29f183699eea88308ea42) | 16,622 | 1,241,541 |
| [Georgetown University Multilayer Corpus (GUM), written documents](https://github.com/UniversalDependencies/UD_English-GUM/tree/8e168382a25686ca6253deb7c4ef839494ddb154) | 7,878 | 812,417 |
| **Combined** | **24,500** | **2,053,958** |

Use the train, dev and test CoNLL-U files at the linked revisions. Include
every EWT document and only GUM documents marked `# meta::modality = written`.
Count each `# text = ` payload once, omitting the prefix and line ending.
Keep case, punctuation, combining marks, internal spaces and repetitions.
Insert no separators between records. The [packaged inventory](../english_gonol/data/frequency_even_235.json)
contains separate counts per corpus and the selected clockwise index for every
observed UTF-8 character. New input never changes the ranking.

SPACE is index zero at twelve o’clock. Rank the remaining characters by
descending combined count, breaking ties by ascending UTF-8 bytes. Number the
117 positions on either side from SPACE toward six o’clock. Place odd ranks
on the left starting at 107 and even ranks on the right starting at 91.
Subtract 19 per pair, wrapping from 1 to 117 on the same side. Because 19
and 117 are coprime, every position is visited once. Measure clockwise turns
as the right position divided by 235, or (235 minus the left position)
divided by 235. For example, `e` is at 128/235, `t` at 91/235 and `ë`
(UTF-8 `C3 AB`) at 114/235.

UCHC supplies this clockwise order to the pinned UCNS `Carrier` in an isolated
English instance. Its exact turns enter the scalar stack before ray placement
and vector addition. Characters outside this sample retain their UCNS scalar
turn without acquiring a frequency rank. The 235-step and 0x110000-step grids
share only zero, which represents SPACE on both. The general `uchc_halving`
API and `uchc-halving` command retain the Unicode grid. English punctuation
geometry version 4 recovers its source from that carrier before checking the reading.

The combined sample places 50.176% of occurrences in the upper semicircle
and 49.824% in the lower. The most frequent run of 21 successive positions
accounts for 20.812%. The starts and stride were selected on this same
sample. Balance on other corpora remains unmeasured.

## Using the English profile

At frame radius `R`, zero-based occurrence `i` among `n` has parent-local
radius `R/2**(n-i)`. Appending places the new participant at `R/2` and halves
every earlier parent radius. Each added disc records one level of depth.
The same native UCNS operation accepts closed words. Their local rays and
original source remain recoverable. The default closed-child direction uses
its root-to-endpoint bearing. The caller can explicitly select the retained
`exit-heading-v1` policy. Input text is literal, including spaces and NUL.

A word is an epicycle relative to its glyphs. A sentence is an epicycle
relative to its words. Each scale exposes two vectors from one set of ordered
operands. `resultant` gives the endpoint of the placed ordinal rays.
`additive_resultant` gives the frame radius times the sum of the children's
complete additive vectors. A scalar contributes a unit vector at its own
SPACE-relative bearing. An additive sum of zero retains its complete ordinal
construction and participates in the next addition.

Install the UCHC package with the `halving` extra, or install the wheel and
supply the exact UCNS checkout via `--ucns-source-root`.

```sh
python -m pip install '.[halving]'
python -m english_gonol bull
python -m english_gonol --sequence bull bull
```

```python
from fractions import Fraction
from english_gonol.unicode_construction import (
    construct_glyph, construct_text, construct_sequence, closed_record, replay_closed,
)
assert construct_glyph("ë").turn == Fraction(114, 235)
word = construct_text("bull", source="example:word")
assert [ray.radius for ray in word.rays] == [Fraction(1, n) for n in (16, 8, 4, 2)]
phrase = construct_sequence((word, word), source="example:phrase")
copy = replay_closed(closed_record(phrase))
assert copy.participants[0].interior is copy.participants[1].interior
assert "".join(copy.recover()) == "bullbull"
assert copy.additive_resultant == word.additive_resultant.scaled(2)
```

Closed English frames carry the native UCNS local-ray packet. Every frame
retains its own radii, relative directions and attached interiors. Replay
recovers occurrence order from the dyadic radii and matches each attached
direction to its closed child. Nonunit child radii and exit-heading bindings
survive nesting and serialization; no source strings or construction receipts
supply the inverse. Original source labels and the choice of a text or sequence
constructor for identical rays cannot be inferred. Coincident endpoint and
exit-heading bindings select endpoint on replay because their geometry agrees.
Older origin-product records remain readable within their original unit-child,
root-endpoint restriction.
At unit frame radius, grouping `AB | C` or `A | BC` gives the same additive
result. Their exact glyph-ray lengths are respectively `(1/4, 1/2) | (1/2)`
and `(1/2) | (1/4, 1/2)`.

Each glyph’s UTF-8 spelling follows from the retained scalar. Encoding width never
enters the halving calculation. This profile accepts the full Unicode scalar
range, excluding surrogate code points. The previous bit-width corpus belongs
to Stack. Use its recorded producer to replay old artifacts.

The [ordinal decisions](ordinal-decisions-2026-10-27.md) record the original
recurrence. The earlier [Stack constructor](https://github.com/The-Interdependency/stack/tree/ffd6e52eb1a50291cb48e2168d82e9bc236ceef4/research/english-gonol)
and native UCNS DiskStack supply its provenance.

## Recovering a closure without an archive

Run `python -m english_gonol --sequence st sl`. The output identifies the
English bearing profile alongside the native packet of local rays and interiors.
The clockwise and widdershins commands use the same packet on their declared
carriers. All three CLI outputs support Mermaid occurrence, affixiation and
containment views. The shared `uchc-halving` command uses the Unicode grid.
For a separate origin-product observation in Python, pass `obj.record()["origins"]` alone to
`english_gonol.unicode_construction.read_geometry`. The inverse recovers
local turns, cuts, order and nesting. Decode the turns with the same profile
that constructed them. An English character cannot simultaneously occupy
its old Unicode position. The products omit arbitrary local radius multipliers, bearing
policy names and external source labels. Materialization costs at least
quadratic space in scalar occurrences.

## Definition candidate

With an open EnglishConstruct reader, call
`reader.definition_geometry(definition_id)`. The input supplies a prime
and exact constituent spans. The first closed child is that prime. Each
word surface is constructed once within the definition. Each occurrence
occupies a distinct position. Character components, including spaces and
punctuation, remain direct scalars. The native inverse recovers them on the
same English carrier as the prime and the word interiors.

`english_gonol.hyperspace_geometry.definition_inner_product(db, word_id, first, second)`
compares two definitions of one prime. For this candidate, each spoke goes
from the prime's terminal mark to one constituent's terminal mark in the
common frame. Compare the three ordered origin blocks and the spoke Gram
matrix using a Frobenius product, extending each block with zeros at the
end. The exact rational results are strings. Squared distance zero means
equality of these matrices. Their magnitude depends on length and scale.
No similarity threshold, sense selection, semantic equivalence or unique
linguistic parse follows. This replaces the distinct word ID count.
