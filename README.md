# UCHC — Unit Circle Hyperspace Constructs

UCHC is the implementation repository for **Unit Circle Hyperspace Constructs**.

Applications consume UCHC; applications do not define UCHC.

UCHC requires Python 3.12 or later. Published wheels, source archives and
verification evidence are listed in [GitHub releases](https://github.com/The-Interdependency/uchc/releases).

## Default English gonol

**frequency even distribution from the corpus selected** uses the
[English Web Treebank and written Georgetown University Multilayer Corpus (GUM)](human/english/docs/halving.md#default-english-gonol).
Run `python -m english_gonol "e të"` with the `halving` extra. SPACE is at
twelve o’clock. Each of the 235 observed characters occupies one equal step.
The shared Unicode constructor and programming-language profiles keep their
original bearings.

## Physical construction parts

Version 0.2.0a13 includes an offline catalog of language-scoped
spellings, their preconstructed native graphs, and source-qualified token and
scanner declarations for C, C++, Fortran, Java, Python, Ruby, Rust and TypeScript.
Use `uchc-parts cpp "++"` or `uchc-parts typescript "=>"` for source uses. Add
`--record` to recover its native packet. [Browse and replay the catalog](docs/LANGUAGE_PARTS.md).

The physical API constructs a new page, scalar or spelling before a grammar
reads it. An empty page contains zero entered occurrences. [Physical pages,
ordered trees and JSON records](docs/CONSTRUCTION_PARTS.md).

## Historical a11 distribution

The [release candidate record](releases/uchc-v0.2.0a11.json) fixes the package
source at `0aa9c7023fdf78632e09af6c253e26957572fe32`. Its wheel and source
archive each passed 298 installed-package tests with no skips in
[package CI](https://github.com/The-Interdependency/uchc/actions/runs/47503681502),
including the complete 88-file runtime/data inventory and all four console
entry points. The [SHA-256 lock](releases/uchc-v0.2.0a11.sha256) identifies
those exact archives and their original CI evidence ZIP.

The release gate rechecks both archives, requires the current 208-file Termux
corpus and fixed Java/C native witnesses, and exercises the existing pubskill
consumer against the locked wheel. Every applicable check at the publishing
commit must pass. The [published release](https://github.com/The-Interdependency/uchc/releases/tag/uchc-v0.2.0a11)
includes both archive receipts.
The [current Termux qualification](docs/CURRENT_TERMUX_QUALIFICATION.md)
records the corpus migration and its exact cross-repository participants.

Install the verified historical a11 archives with these commands.

```sh
gh release download uchc-v0.2.0a11 --repo The-Interdependency/uchc \
  --pattern 'uchc-0.2.0a11*' --pattern 'uchc-v0.2.0a11.sha256' \
  --pattern 'uchc-v0.2.0a11-source-evidence.zip'
sha256sum -c uchc-v0.2.0a11.sha256
python3.12 -m pip install ./uchc-0.2.0a11-py3-none-any.whl
uchc-operators '2 <= 2' --profile rational
```

Install `./uchc-0.2.0a11-py3-none-any.whl[mermaid]` to include the exact UCNS
producer required for Mermaid construction and replay. Other geometry extras
are described in their domain guides. Source builds from later commits are
separate artifacts: README changes affect wheel metadata, so a rebuilt a11
wheel cannot replace the locked release bytes.

The release keeps its tag at the package source commit. Reruns verify existing
assets and never move the tag or replace an asset. Original source evidence
and the newly generated wheel/sdist corpus receipts are published with the
archives. Historical `ordinal-halving-v1`, a3, a4 and a5 release tags, assets
and locks retain their original identities; their executable release workflows
have been replaced by the a11 gate. Publication does not complete every domain's
[migration and authority gates](docs/MIGRATION.md).

## Mathematical and logical expressions

The operator command evaluates exact rational arithmetic and two-valued logic
under an explicit notation profile. `uchc-operators 'a ^ b'` asks which meaning
of the caret applies. With `--profile rational --bindings '{"a":2,"b":3}'` it
returns 8. In the Boolean profile, two true operands return false. Follow
[operator definitions, answering questions and replay](docs/CONTEXTUAL_OPERATORS.md).

## English punctuation

The punctuation profile introduced in 0.2.0a9 recovers grammatical roles from written punctuation.
In `Let’s eat Grandma!`, Grandma is the object of *eat*. In
`Let’s eat, Grandma!`, she is the addressee and the food is unspecified.
Each event includes the rule it used and exact Unicode scalar offsets. Read
`record["definitions"][event["rule"]]` for the definition and its source.

```sh
uchc-punctuation "Let’s eat, Grandma!"
uchc-punctuation --definitions
uchc-punctuation --file passage.txt > reading.json
python -m english_gonol --punctuation --replay reading.json
```

Python exposes `parse_punctuation` and `replay_punctuation` in
`english_gonol.punctuation`. Complex or ambiguous constructions can retain
unresolved punctuation, speakers and antecedents. The extraction manifest
records the exact Stack source for the parser and its tests.

## Rust 2021 source construction

UCHC 0.2.0a8 preserves UTF-8 Rust source and tracks the origins of its
normalized input. Its unsigned function profile records local shadowing,
mutable assignments and explicit wrapping addition with native ordinal closures.
[Construct and replay Rust](programming/rust/README.md).

## C17 source construction

UCHC 0.2.0a7 preserves UTF-8 C source byte-for-byte and records the physical
origins of trigraph replacement and backslash-newline splicing. An optional
unsigned integer function profile follows local bindings and 32-bit arithmetic.
[Construct and replay C](programming/c/README.md).

## Java source construction

UCHC 0.2.0a6 constructs and replays UTF-8 Java source with a native UCNS
glyph for every physical Unicode scalar. The Java SE 21 translation view
retains the physical source spans behind Unicode escapes and line terminators.
An optional static integer method profile tracks local declarations and writes,
wraps arithmetic at 32 bits, and closes the method using ordinal halving.
[Construct and replay Java](programming/java/README.md).

## C++23 source construction

UCHC 0.2.0a5 constructs UTF-8 C++ source with native UTF-32BE glyphs. Its
optional integer program profile closes tokens, statements, lexical blocks and
the function with ordinal halving. Each read identifies the declaration and
the write supplying its value. [Construct and replay C++](programming/cpp/README.md).

## Python source construction

The Python constructor in 0.2.0a4 assigns one native UCNS identity to every
decoded Unicode scalar. Each occurrence retains its original source address.
The character table stores the four UTF-32BE bytes, UTF-8 spelling, exact
SPACE-relative bearing and optional Public Gonol position. Original file bytes,
including encoding markers, replay independently of the Unicode encoding.
See [Python construction and migration](programming/python/README.md).

## Ordinal radius-halving

The public English construction stacks glyph occurrences into words and closed
words into larger constructions using the same geometric radius-halving rule.
At frame radius one, `bull` places its occurrences at 1/16, 1/8, 1/4 and 1/2.
Each character retains its exact identity and selected bearing. A word is an epicycle
relative to its glyphs. A sentence is an epicycle relative to its words.
The default CLI returns native local rays with ordinal placement, child-local
radii and attached directions. Definition comparison
uses an experimental product of ordered geometry and prime-relative spokes.
See [installation, recursive use and replay](human/english/docs/halving.md).

The [Stack workspace](https://github.com/The-Interdependency/stack/tree/main/research/english-gonol)
continues the 16 b rad encoding experiment. Its fixed-width records and
equal-radius corpus replay are specific to that profile. UCHC 0.2.0a1 preserves
the previous adapter at its exact revision. The dictionary response continues
to expose source-ordered definition evidence through `evidence_card`.

## Earlier Public Gonol recursive English attachment

Start with [candidate installation, use and acceptance](docs/RECURSIVE_INTEGRATION.md).

The [recursive attachment profile](human/english/docs/recursive-stack.md) stacks
glyphs into words and closed words into sentences using one native UCNS operation.
Compound joins preserve component-local radii; both origin views replay exactly.

```bash
python -m english_gonol.attachment_construction word bull
python -m english_gonol.attachment_construction compound bull shit
python -m english_gonol.attachment_construction sequence bull shit --bearing root-endpoint-v1
```

Install the exact UCNS producer named by the
[work graph](docs/work-graphs/english-recursive-attachment-v1.json).
The [extraction receipt](human/english/experiments/recursive-attachment-v1/extraction.json)
binds Stack source, tests and import closure. `RecursiveStructuralField` preserves
corpus admission, sentence closure, source punctuation/SPACE and every occurrence;
it overlays a typed whole lexical definition owner. Historical ordinal and
structural APIs remain versioned replay interfaces.

**hmmm:** the closed-word bearing functional remains unselected; both named
candidates are explicit. Numerical definition attachment, expanded glyph
inventory, punctuation geometry and graduation remain open.

## Domains

```text
human/
  english/       extracted from Stack; see migration gate evidence
  spanish/       forthcoming

programming/
  c/             C17 UTF-8 source and scoped unsigned integer functions
  java/          UTF-8 source, Java Unicode translation and scoped integer methods
  cpp/           UTF-8 source and scoped integer bindings
  python/        extracted from Stack; see migration gate evidence
  typescript/    forthcoming
  rust/          Rust 2021 UTF-8 source and scoped u32 functions

shared/
  polyglot/      cross-language label attachments to UCNS identities
```

The construct is the implementation. UCHC does not separate a nominal specification layer from a hidden implementation that actually defines the construct.

## Authority boundary

- **UCNS** owns gonol objects, constructors, Public Gonol carrier geometry and other UCNS geometry.
- **[METAPAT v5](docs/MIGRATION.md#current-metapat-semantics)** owns affixiation semantics where consumed.
- **Stack** remains the current forge and implementation owner for the English and Python gonol workspaces until migration is verified.
- **UCHC** is the intended independent implementation/public-contract boundary for the migrated hyperspace constructs.
- Consumer applications, including visualization applications, consume UCHC and may project it aesthetically; they do not create canonical UCHC structure.
- EDCM may measure/evaluate completed constructions. It does not define them.

Repository placement transfers none of UCNS geometry, METAPAT semantics, proof status, measurement validity, or empirical status.

## Extraction source identities

Scaffold baseline:

- Stack: `The-Interdependency/stack@ca190204de25de240662bb438af80c8dc405cea6`
  - English: `research/english-gonol/`
  - Python: `research/python-gonol/`
- UCNS: `The-Interdependency/ucns@1cf10c2df2541a332a77f2ed3feda0c6bef4abcc`
- METAPAT: `The-Interdependency/metapat@e4165b0cac9eca41daef9c2f941881028ca55d48`
- skill-lib: `The-Interdependency/skill-lib@9a04120686ee4e03338eaf14a81073e467aecfe8`

The English source baseline includes the implemented language hyperspace constructor at
`research/english-gonol/english_gonol/hyperspace_construct.py`.

## English baseline

At the pinned Stack baseline, the completed English hyperspace construction reports:

- 118 admitted source-scalar glyph identities;
- 164,864 word axes;
- 185,155 definition axes;
- three distinct origins: glyph `O_G`, word `O_W`, and per-word definition `O_D(w)`;
- lossless promotion and recovery;
- construction-derived origin attachment;
- cross-frame composition through shared word and glyph identities;
- full-corpus receipt `38b51ab5ebcf7d3e95f3b29700a170d1e7b6d3342dd6088171c5c078a08753d2`.

Carrier position and axis participation are distinct roles of a glyph gonol.

## Hilbert inference target

The axis-native Hilbert correction is currently forged in Stack, which remains
the implementation owner until its UCHC graduation gates complete. It entered
the package in candidate `0.1.0`; the
[historical extraction inventory](docs/package-extraction-ca69c600.json)
binds that increment to Stack `ca69c60032a079585ccb89d5cc7aba67f637df55`.
The [current inventory](docs/package-extraction.json) retains the per-file source identities.

```text
glyph axes
  -> ordered glyph-axis tensor
  -> closed word
  -> word axis
  -> ordered higher-scale tensor
```

The target basis comes from the already-declared language axes rather than
external Cartesian `x/y/z` coordinates. A word preserves its exact ordered
glyph construction when closure promotes it into its own higher-scale word
axis.

The Stack candidate binds every axis to the exact construct artifact, requires
an explicit scalar field (`R` or `C`), defines only origin-local
orthonormal inner products, and fails closed on cross-origin/cross-construct
products. The exact merged producer is
`The-Interdependency/stack@6504ed963d93836f66fc88e354fe52809a1a3b7a`.
See [the provisional migration contract](docs/HILBERT_INFERENCE.md); these
Hilbert helpers are available as an extracted candidate in this package. The
future frame bridge remains unimplemented.

The dictionary response records ordinal, semantic-evidence and context values for
each definition. The definition ID links those values to their corpus source.

## Polyglot identity layer

UCHC now has a shared candidate relation layer for language labels that attach
to one UCNS geometric identity. The UCNS producer owns the axis-circle position
and identity digest; UCHC records language/register surfaces, provenance, and
supersession history without recomputing geometry or asserting direct
word-to-word equality.

A rename therefore changes the attachment, not the referent:

```text
heart   ─┐
cardiac ─┼──► same UCNS identity
cardíaco ┘
```

See [Polyglot identity layer](docs/POLYGLOT.md). Language-specific admission and
semantic partitioning remain owned by the individual language implementations.
The integration gate consumes the exact UCNS producer recorded in the shared
[polyglot work graph](docs/work-graphs/polyglot-circle-identity-v0.json), currently
merged UCNS `905e66964a495d7596a577bb64e4158db9465864`; the graph is the single checkout
pin and changing it reruns the cross-repository proof.

## Repository layout

- `human/` — human-language UCHC implementations.
- `programming/` — programming-language UCHC implementations.
- `shared/polyglot/` — UCHC-owned cross-language label attachments; no UCNS geometry is reimplemented here.
- `docs/` — authority, migration, and domain-boundary records.
- `schemas/` — machine contracts after their owning implementation requires them.
- `tests/` — cross-domain conformance tests after migration begins.

No shared `core/` gonol geometry is defined here. Shared geometry is consumed from UCNS rather than reimplemented.

## Usage guidance

English and Python implementations have been extracted, but domain graduation is incomplete.
The receipt-bound English input API is a release candidate, not evidence of a
completed neural inference engine. See [inference input usage](docs/INFERENCE_INPUT.md)
and [Hilbert inference target](docs/HILBERT_INFERENCE.md).
Build the candidate with `python -m pip wheel --no-deps . --wheel-dir dist`,
verify its SHA-256, and install that exact wheel without an editable/source-tree path.
The [input work graph](docs/work-graphs/inference-input.json) records the exact
source authorities used for the input extension; the
[Hilbert work graph](docs/work-graphs/hilbert-inference.json) records the exact
authorities for the axis-native state correction.

Migration order:

1. preserve the exact Stack source identity and receipts;
2. move one domain implementation without semantic or geometric redesign;
3. run its existing tests and replay gates in UCHC;
4. compare behavior/receipts against the pinned Stack source;
5. update the former Stack workspace to consume the released UCHC artifact;
6. only then declare that domain graduated.

## Immutable English artifact

- generated construct file: `construct.db` (not tracked in Git; full-corpus CI materializes and verifies it)
- sha256: `af609bbba504f95e349f3c1a30aa42923acc8e48c1e67bb481521dbf7e49162b`
- full-corpus receipt: `38b51ab5ebcf7d3e95f3b29700a170d1e7b6d3342dd6088171c5c078a08753d2`

The packaged Stack-forged Hilbert candidate consumes this same construction
without altering its receipt. Its exact extraction does not complete the
[migration gates](docs/MIGRATION.md): released-artifact reconsumption and a
scoped authority-transition receipt remain necessary. Historical construct and
candidate receipts retain their original scope.

## License

The physical construction files identified in [NOTICE](NOTICE) retain MPL-2.0.
The grammar-derived catalog inputs retain their [upstream MIT notices](LICENSES/language-parts).
Other UCHC code is licensed under the Functional Source License, Version 1.1, ALv2 Future
License (SPDX: `FSL-1.1-ALv2`). The licensor is Erin Spencer. The full terms are
in [`LICENSE`](LICENSE). Under its Grant of Future License, each version converts
to the ALv2 Future License on the second anniversary of the date it is made
available. [`NOTICE`](NOTICE) records that parts of the English Gonol code were
published earlier under other terms in The-Interdependency/edcm, and it credits
the Open English WordNet input. This section is a licensing map, not legal advice.

## hmmm

- canonical Hilbert scalar field (`R` or `C`);
- exact geometry of definition-axis orthogonality;
- cross-origin inner products, angles, and attachment geometry beyond the implemented construction-derived attachment relation;
- amplitude/phase, sense-selection, and learned inference operators;
- sentence-axis promotion relation;
- stable release and released-artifact verification of the extracted Hilbert candidate;
- continuum lift-selection law;
- stable release, published-artifact reconsumption, and domain graduation;
- Spanish and TypeScript admission/construction profiles; broader Rust semantics beyond the shipped bounded profile.

The implementation preserves these boundaries rather than filling them with invented structure.

## Mermaid flowchart candidate

Install the exact wheel with its `mermaid` extra as described above. See the [bounded profile](programming/mermaid/README.md). Export a saved UCHC record with `uchc-mermaid export input.json diagram.mmd --view occurrence`. The profile guide lists all 15 supported record/view combinations.

## English perpendicular grids and corpus heat

The opt-in [lexical grid](human/english/english_gonol/lexical_grid.py) uses
the same 235-position English inventory and exact Unicode fallback. Install
with `python -m pip install ".[grids]"` in a fresh environment. For this
candidate use the grids extra alone, since older extras pin a previous UCNS.

Use the YAML tree of [OEWN 2025](https://github.com/globalwordnet/english-wordnet/tree/dc343f2683279ecbb13fab4e2fd778d7b162d287/src/yaml)
and the roots of [EWT](https://github.com/UniversalDependencies/UD_English-EWT/tree/491be069d36e378f67c29f183699eea88308ea42)
and [GUM](https://github.com/UniversalDependencies/UD_English-GUM/tree/8e168382a25686ca6253deb7c4ef839494ddb154).
Respect the source licenses when distributing derived data.

```sh
python -m english_gonol.lexical_grid english-wordnet/src/yaml english.db --workers 4
python -m english_gonol.grid_heat english.db UD_English-EWT UD_English-GUM maps
```

Each spelling uses cumulative headings and ordinal halving. Each definition
closes over exact runs of whitespace, word characters and punctuation or other
symbols. The grouping is declared. The geometry preserves it. Each lemma is
the central interior of a unit star of all its definition occurrences across
senses. Duplicate spokes survive. Parts of speech, forms and sense identifiers
are source indexes. Their meaning is not inferred from geometry. The older
definition chain experiment remains separate.

```python
import sqlite3
from english_gonol.lexical_grid import restore, surfaces
from ucns.normal_grid import separate, normal_vectors

db = sqlite3.connect("english.db")
key, = db.execute("""SELECT c.root FROM words w JOIN stars s ON w.root=s.owner
                    JOIN centered c ON s.root=c.local WHERE w.surface=?""", ("halve",)).fetchone()
center, satellites = separate(restore(db, key))
print(surfaces(center), surfaces(satellites))
print(list(normal_vectors(satellites)))
```

The frame table stores rational turns, reciprocal radii (zero denotes the
center), links to shared interiors and exact perpendicular vectors. Only this table is needed to read a
given root. The affix inventory supplies operation descriptions, families and
usage notes as dependent interiors. These are declarations, not a rule for
classifying ambiguous usage. The examples table preserves h / a / l / ving
and the observed context of ving without generalizing it to every -ing word.
The characters table covers curated entries with content.

Heat uses every scalar of each CoNLL-U text payload, without separators or
normalization. Only written GUM documents contribute. Angular slots are fixed.
Intensity uses a common log scale of counts per million, with gray for zero.
The CSV retains exact counts. No sense, dependency or morphology is assigned
by substring matching. The corpora are the ones that informed this inventory,
so their counts are descriptive and do not establish semantic accuracy.

### Transported grid coordinates

The grids extra uses UCNS perpendicular transport. SQLite user_version 3
stores each spoke as [turn numerator, turn denominator, reciprocal radius,
child reference, vector block]. Each component is a list of axis path indices
followed by a numerator and positive denominator. Zero components retain
their axes. In order of increasing radius each sequence block extends the
previous vector with its new components. Unit satellites and zero-radius
centers store their complete vectors. The reader assembles these coordinates
from the blocks themselves. UCNS checks the stored vectors against the
actual attached geometry across each recursive boundary.

Opening version 0 or 2 reconstructs the vectors from complete interiors
in memory and checks the original turns, radii and any stored squared
heights. Those reconstructed vectors are derived observations. Earlier
exports cannot reconstruct missing interiors from squared lengths alone.
Rebuild from source to persist v3. Do not mix row formats.

Use lexical_grid.completions(masked, slot, candidates) for a definition
sequence with one interior replaced by (). The observed attachment remains.
The candidates are complete child grids. The iterator yields all native
fits without ranking. A missing interior in otherwise measured geometry
is a different problem from predicting a word in previously unseen text.
If the child is removed before construction, no later measured vector or
heading is available to constrain it.

### Recursive English heat and gap replay

After building the v3 database with the pinned inputs above, run from the repository root.

```sh
python -m english_gonol.recursive_heat english.db UD_English-EWT UD_English-GUM heat --workers 4
python -m english_gonol.heat_inference english.db heat --workers 4
python tools/english_heat_atlas.py heat
```

Open heat/English-Heat.html in a browser with gzip DecompressionStream support.
Use the same database and map directory throughout. Treat CSV text as untrusted
corpus strings and disable spreadsheet formula evaluation.

- frames.csv includes cold frames, ordered child references and repeated incidences.
  Arity counts placements, excluding the star center. Primitive placements are
  the characters of a spelling. arity.csv groups the frames by role and arity.
- glyphs.csv records exact primitive turns and all six direct, center and inherited
  heat channels, including Unicode fallback characters outside the 235-slot
  inventory. Every inline glyph occurrence receives its parent's exposure;
  repeated glyphs contribute repeatedly. The inventory observation does not
  inherit from itself. Rebuild old projections and heat directories: inference
  rejects archives without this primitive heat table.
- Direct heat counts case-sensitive, run-aligned spans within each record, including
  overlaps. Inventory glyphs count individual characters. runs.csv gives observed
  units and records.csv gives complete reconstructed sequences with multiplicities.
- Center heat counts matching spellings, including all possible senses.
  affixes.csv counts literal prefix or suffix boundaries with an adjacent word
  character. Such matches include homographs and overlapping possibilities.
- Inherited heat passes each parent's total through each stored child placement.
  A local star mirrors its centered view's trigger. Only the centered view
  propagates it. Do not add those views or interpret paths as corpus frequencies.
  Inherited exposure includes the dictionary being queried.

The ten fixed prompt pairs supply candidate interiors from the context star.
Shift 1 rotates the context by one. For each alphabetic definition slot,
measured replay retains the observed joint. The blank discards all measurements
of the missing placement and retains only intact run interiors. Heat admits every
proposal with positive multiplicity, without similarity, frequency ranking,
semantic labels or tie breaking. The four independent views use run occurrence,
inherited spelling exposure, the nearest nonspace run on each available side
(with intervening spaces), or the complete proposed definition as a corpus span.
The latter two use exact ordered geometry within individual records.
trials.jsonl lists those four count pairs in that order (EWT, written GUM).
inference.csv separates unique correct, unique wrong, ambiguous and absent.

For the pinned build, 510,057 frames and 23,258 distinct records cover 24,500
record occurrences. Across 735 blanks the combined nearby view yielded 23
correct, 75 wrong, 170 ambiguous and 467 absent. Shifted contexts yielded
21, 61, 156 and 497 respectively. Measured replay recovered 292 versus 228
with no wrong answers before heat. These are descriptive probes on all splits,
with supplied candidates and no evidence here of reliable semantic inference.

### Recursive geometric attention probe

Use a fresh copy of the recursive heat directory. The command replaces its
trials.jsonl and inference.csv, retaining every baseline mode in the new run.

```sh
python -m english_gonol.heat_inference english.db heat --workers 6 --attention
```

For each proposal construct left-to-candidate and candidate-to-right UCNS
comparison gonols from the nearest intact nonspace run interiors. With two
neighbors compare those comparisons. Recompute the geometry at each gap.
Do not transport the missing joint into blank attention. Punctuation remains
eligible and whitespace remains in the exact corpus windows.

- contact admits an exact placement shared with at least one neighbor.
- common requires contact on the same radial path on both sides.
- repeat requires the same directed turn and full normal difference on a
  common radial path on both sides, including zero differences.

A missing side supplies no evidence for bilateral modes. Each condition is
reported independently, both alone and intersected with each positive heat
layer. No frequency ranking, similarity threshold or semantic tie breaker
is applied. The optional admitted field lists successful conditions only.
No attention profile is reused across trials.

hmmm — This probe uses local radial alignment. A first placement has no
normal component, so a contact can be as little as one coincident initial
glyph of two equally long runs. The corpus and dictionary constrain the
experiment, and the supplied candidates limit what can be recovered.

On 735 genuine blanks per condition, combined nearby heat with contact
gave 1 unique correct, 36 wrong, 14 ambiguous and 684 absent. The shifted
control gave 1, 36, 13 and 685. Both recovered the same "the" in bank.
With nearby heat, common and repeat each left all 735 gaps empty in both
conditions. Heat alone gave 23 correct for the original pairs. This
falsifies an improvement in unique correct coverage for this probe.

### Extended shape observations

The same `--attention` run now calls `ucns.shape.inspect` for each proposal.
For the two-sided case the third comparison overlays both comparison
gonols. Each worker receives only the candidate pool and intact neighboring
runs. It returns the successful conditions for that gap, discarding the
measurement tree. Limit BLAS to one thread per worker for small charts.

Seven further conditions are reported independently alongside the three
earlier conditions. Each can combine with each heat layer. For one-sided
conditions either available neighbor suffices.

| Suffix | Exact admission |
| --- | --- |
| projected | Same consecutive radius ratio and relative turn in the carrier plane |
| sector | Shared scale-free sector including the normalized perpendicular Gram entries |
| congruent | Same full sector and same starting radius |
| mirror | Same scale-free sector with opposite relative turn |
| boundary | Positive shared radial segment with matching normal slopes |
| bilateral | The same sector survives the comparison of both comparisons |
| axis | The two projected charts share a reflection axis through their origin |

A one-ray chart has a reflection axis but no sector. The plane-only and
full-coordinate conditions are distinct probes. A shared sector need not
make the complete words congruent. Angular and volume estimates, bends,
centroids and other floating-point diagnostics remain available through
the on-demand UCNS tree. They supply no thresholds or weights. Each gate
uses exact geometric incidence. Positive heat is still the only corpus
admission condition. These are descriptive probes on the original trials.

On combined nearby heat the original pairs produced 4 unique correct
completions under projected sectors, 1 under full sectors and 7 under
shared radial boundaries. The shifted controls produced 4, 1 and 6
respectively. No added condition improved unique correct coverage over
nearby heat alone (23 original, 21 shifted).

### Inter-scale blank experiment

With a fresh copy of the heat directory and the pinned grids dependency, run

```sh
python -m english_gonol.heat_inference english.db heat --inter-scale --workers 6
```

This experiment uses the same pools, shifted contexts, heat multiplicities
and baselines. It rebuilds the blank from intact sides and each proposed
run. Remove the entire queried satellite before reconstructing its star.
The worker receives the center and intact siblings, never the original
joint, missing answer, measured fits, or old coordinates of the affected
branch. The remaining satellites stay fixed. They do not vote on a gap.

| Suffix | Lower placement | Receiving placement |
| --- | --- | --- |
| span | Glyph in candidate | Candidate in exact nearby span |
| gloss | Glyph in candidate | Candidate in complete proposed definition |
| star | Candidate in definition | Definition in centered lemma star |
| chain | Both adjacent landings on the same glyph → run → definition → star path | Both required |

Each suffix also has a rigid control, e.g. rigidgloss. Only complete native
landings produce these observations. No heat threshold beyond occurrence,
feature lookup, classifier, inferred relation label, external similarity
function or ranking supplies a link. The suffixes report distinct probes.
The measured baseline still sees the joint. Inherited heat still includes
the dictionary. Use blank modes and direct corpus heat for the independent
gap comparison. landings.jsonl follows trials.jsonl line order and counts
the first coordinate that prevented each lifted landing, per proposal
and glyph for span/gloss and once per proposal for star.

The choice of chart has consequences. A glyph at zero-based index k
carries k parent axes. The receiving sequence at index i carries i.
Support agreement requires k = i. With dyadic radii this also requires
equal arity. A star branch carries one parent axis and unit radius.
To reach it from a sequence the candidate must be both second and last.
None of the probed definitions had exactly two runs. Thus zero star and
chain coverage here follows from this transport law regardless of heat.
Even success in two singleton sequences has no discriminating power.

hmmm — Alignment of axes across scales remains a research choice.
These exclusions describe this construction, not a limit on inference
from recursive geometry in general.

### Simultaneous recursive and inter-scale attention

For the joint experiment pass **both flags**. The one-flag invocations above
replay the earlier isolated controls. Use the v3 database, the matching
recursive heat directory (frames, arity, records and runs CSV files) and
the UCNS revision pinned by the grids extra. From an installed checkout

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m english_gonol.heat_inference english.db heat --attention --inter-scale --workers 6
```

The entry point replaces joint-trials.jsonl and joint-inference.csv in
that folder. Keep earlier outputs separately. Check the exit status before
reading results. The full map scan checks contiguous frame IDs, grouped
arity totals, record-to-run counts and glyph coverage. These consistency
checks do not authenticate the source. Use the corpus pins above.

**Construction.** The original ten pairs and one-step rotation define the
pools. Alphabetic targets are chosen by the harness. All supplied interiors
remain eligible, including SPACE and punctuation. Drop the queried branch.
Spawn workers with intact sides, a center, its other definitions and their
counts, a pool of closed interiors, the exposure maps for glyphs, runs and
centers, and two exact span counts per proposal. Workers receive no measured
fits, queried joint, answer field or definition index. Supplied definitions
and inherited exposure can still contain the same material.

UCNS compares the candidate to the comparison of its two nearest intact
nonspace neighbors, or to the single available neighbor. Intervening spaces
stay in the window and whole. A missing pair of neighbors gives an explicit
abstention. Every occurrence has its own path. The same constituent ray
must survive the recursive comparison, its full overlay, the window, the
whole definition and the centered star. UCNS carries it through the actual
joint orientation. See `ucns.joint_attention` for the exact half-disk
construction and its projection limits. The old exact point landing
does not veto this path.

**Multiplicity.** Each ray exists once plus its selected number of copies.
The six channels are direct, center and inherited in EWT, then the same
three in written GUM. Glyph counts act on local bearings. Run counts act
at their placements. Spelling aliases share direct observation and add
inherited paths. Unit center counts include matching definition, affix,
character and example triggers, counting each local/centered pair once.
Intact siblings carry their own definition counts and the center carries
its definition-star trigger. For a newly constructed span use only its
own exact corpus occurrences, including overlaps. Window and definition
counts act on their respective exits and the latter on the new satellite.
There is no inherited lookup on a proposed definition. These are distinct
placements of exposure, not independent observations or probabilities.

**Reading the output.** Each candidate entry contains its six counts, two
EWT/GUM pairs (window, whole) and an array of exact path masks in the order
below. Bit zero is the first constituent. Zero means no surviving path,
null means no local operand. The harness reports all admitted candidates.
It never sorts by heat, chooses a winner, consults a semantic graph or
applies an external similarity or relation model.

1. cold, presence, ewt, gum, direct, center, inherited, full. Cold includes
   only the geometry. Presence adds one copy at any exposed placement.
   EWT and GUM each include their three channels. The next three isolate
   channels across corpora. Full adds all six counts.
2. without_center, without_siblings, local_only, without_local,
   without_inner. Each changes one part of full. Removing the center also
   removes its orientation and offset. The last control removes just the
   independent inner comparison requirement, retaining its overlay.

**Observed on the pinned inputs.** The same 735 blanks were evaluated twice.
The original pools contained 292 true choices and the rotated pools 228.
One gap per condition had no local operand. The experiment covers all
corpus splits, so these results cannot establish out-of-sample inference.

| Full maps | Proposals | Admitted | Unique correct | Unique wrong | Ambiguous | Absent | Truth among alternatives |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Original | 60,301 | 13,829 | 0 | 67 | 575 | 93 | 31 |
| Rotated | 52,646 | 11,221 | 0 | 77 | 564 | 94 | 27 |

In the original condition, removing the center changed 7,006 individual
admissions, dropping siblings changed 7,750 and removing the inner
requirement changed 1,902. Replacing multiplicity with presence changed
16,955. Across an independent supply of the 735 correct runs alone, 131
survived full attention. All 520 appearances in the original and rotated
pools had identical masks to their single-proposal controls.

hmmm — The new construction can admit alphabetic answers and respond to the
whole. No unique correct completion emerged under full attention. Compare
true paths lost at each scale before inferring a semantic advantage.

### Native sweep experiment

Install the grids extra. Use a fresh copy of the complete v3 heat directory.
This opt-in replay reconstructs the closed questions and the two original
pools from ordered definition incidences in frames.csv. The previous
joint experiment remains available. This command replaces swept-trials.jsonl
and swept-inference.csv in the supplied directory.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m english_gonol.swept_inference english.db heat --axial --workers 7
```

The same placement and span machinery supplies EWT and written GUM direct,
center and inherited counts. The driver supplies the gap, context pool,
segmentation and centered charts. Only intact geometry, occurrence counts
and placement enter the solver. No answer, label, fit, classifier, similarity
rank or tie breaker enters the decision. Full heat includes the original
dictionary exposure and all corpus splits. This is a replay, not a held-out
generalization result.

UCNS constructs the full transverse orbits in native coordinates. For each
axis, balance the integrated squared radii of the walk and spokes on the
two sides of an oriented diameter. The same open interval must survive
each active axis of the inner comparison, local overlay, window, definition
and placed star. A nonzero width admits a proposal. More than one admission
is ambiguous. Each candidate row stores widths in turns for full heat,
the unheated sweep and heated unswept tip lengths squared, in that order.
A missing local operand yields null. See ucns.native_sweep for precision
and the purely planar case.

| Pool | Mode | Unique correct | Unique wrong | Ambiguous | None | Answer retained |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Original | Full | 0 | 20 | 293 | 422 | 25 |
| Original | Cold | 0 | 14 | 234 | 487 | 25 |
| Original | Unswept | 0 | 10 | 701 | 24 | 145 |
| Rotated | Full | 1 | 25 | 288 | 421 | 26 |
| Rotated | Cold | 0 | 22 | 223 | 490 | 18 |
| Rotated | Unswept | 0 | 12 | 703 | 20 | 117 |

The 735 gaps were used twice. The answer was available in 292 original
and 228 rotated pools. Of 112,947 proposals, 109 lacked a local operand.
Full heat admitted 12,019. Removing heat changed 12,066 decisions. Sweeping
removed 49,370 admissions and added one relative to the continuous unswept
control. In the only unique correct case, the rotated pool left “the” for
bank. Its identical width of 17/470 turn in the original pool coincided
with six additional admissions.

hmmm — Unanimity across all axes loses most known answers. With answers
supplied singly, 77 had positive width versus 366 unswept. Collapsing the
normal vectors to their lengths before sweeping changed 39 decisions.
The observed shape sensitivity does not establish semantic sufficiency.

### SPACE-axis blank replay

With the grids extra and a complete v3 heat directory, run

```sh
OPENBLAS_NUM_THREADS=1 python -m english_gonol.swept_inference english.db heat --space --workers 7
```

This writes space-trials.jsonl and space-inference.csv. The explicit --axial
command runs the earlier all-axis experiment. The new solver uses
the English 235-position carrier with SPACE at zero. Each native chart
uses the SPACE-axis transverse second moment. At each direction the
signed half-turn waves interfere before the positive intervals are
transported through attachments and intersected. The comparison and its
nested overlay share local zero. The window and definition have separate
candidate joints. The star also includes the center exit turn.

Full sums direct, center and inherited copies from EWT and written GUM
on the existing recursive placements, with observed span counts. Cold
uses one copy per occurrence. Untransported keeps full heat and aligns
all local zeros without carrying joint offsets. Widths follow that order.
Positive common width admits a proposal. No answer label, external
semantic relation, ranker or tie breaker participates in that decision.
The previous context pools constrain which words can be proposed.
The two pools reuse the same blanks. Heat includes dictionary exposure.

| Pool | Mode | Unique correct | Unique wrong | Ambiguous | None | Retained / available |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Original | Full | 0 | 5 | 721 | 9 | 172 / 292 |
| Original | Cold | 0 | 4 | 727 | 4 | 183 / 292 |
| Original | Untransported | 0 | 2 | 719 | 14 | 147 / 292 |
| Rotated | Full | 0 | 5 | 719 | 11 | 141 / 228 |
| Rotated | Cold | 0 | 7 | 723 | 5 | 141 / 228 |
| Rotated | Untransported | 0 | 4 | 716 | 15 | 113 / 228 |

Of 112,947 proposals, 109 lacked a local comparison operand. Full
admitted 69,514. Removing transport changed 47,149 decisions and
removing heat changed 44,733. In the original halve blank “divide ___
two”, by had width 15/94 turn and survived alongside 26 alternatives.
The earlier all-axis rule excluded it. The comparison with the earlier
run changes both axis selection and phase transport.

hmmm — Transport raised combined retention from 260 to 313 out of
520 available answers. Unit copies retained 324. All ten unique
full decisions were wrong. Positive common support fails as a
standalone selector on these blanks.

### Non-time harmonic replay

Run with the grids extra and the complete v3 heat directory.

```sh
OPENBLAS_NUM_THREADS=1 python -m english_gonol.swept_inference english.db heat --harmonics --workers 7
```

UCNS #279 carries the SPACE-axis transverse mass and both joint offsets.
Each chart sums complex waves before taking its positive directional
support. The gap solver intersects these supports across comparison,
nested overlay when present, window, definition and centered star.
Each non-null harmonic-trials.jsonl candidate lists widths in turns
in the order below. harmonic-inference.csv records blank outcomes.

Full combines one angular cycle with +1/4 turn per octave. Reciprocal
uses -1/4. Angular and scale each drop the other phase term while
preserving native mass. Cold gives one copy per occurrence instead of
the heated multiplicity. All other lanes use the same six recursive heat
channels and observed spans as the SPACE replay. No answer labels,
semantic relations or learned weights enter the solver. Context still
limits proposals and heat includes dictionary exposure. The two pools
repeat the same 735 blanks. No lane selects winners from another lane.

| Pool | Mode | Unique correct | Unique wrong | Ambiguous | None | Retained / available |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Original | full | 0 | 11 | 706 | 18 | 157 / 292 |
| Original | reciprocal | 0 | 13 | 706 | 16 | 125 / 292 |
| Original | angular | 0 | 4 | 717 | 14 | 157 / 292 |
| Original | scale | 0 | 59 | 365 | 311 | 96 / 292 |
| Original | cold | 0 | 5 | 725 | 5 | 157 / 292 |
| Rotated | full | 0 | 14 | 700 | 21 | 106 / 228 |
| Rotated | reciprocal | 1 | 12 | 704 | 18 | 106 / 228 |
| Rotated | angular | 0 | 4 | 716 | 15 | 124 / 228 |
| Rotated | scale | 0 | 63 | 360 | 312 | 73 / 228 |
| Rotated | cold | 0 | 4 | 725 | 6 | 121 / 228 |

Of 112,947 proposals, 109 lacked local comparison. Full admitted
55,062. Its decisions differed from reciprocal on 62,297 proposals,
angular on 53,918, scale on 52,611 and cold on 44,427. Against the
signed half-turn SPACE experiment, 54,194 decisions changed. That
comparison changes the waveform too. Use angular to isolate scale phase.

hmmm — Full retained 263/520 available answers versus angular 281/520
and earlier SPACE 313/520. All 25 full singletons were wrong. Reciprocal
isolated “a” once in the rotated bank pool and missed on 25 singletons.
This four-octave phase choice failed to improve unique recovery in full.

### Spin relative to the examined gonol

Use the grids extra and the complete v3 heat projection.

```sh
OPENBLAS_NUM_THREADS=1 python -m english_gonol.swept_inference english.db heat --perspective --workers 7
```

The solver uses the same proposals, placement, SPACE moments and
recursive EWT and written GUM multiplicities as the harmonic replay.
Each candidate supplies its own observer before answer scoring.
UCNS #280 transports its exit angle and radius into each chart.
One winding per relative octave is an experimental hypothesis.
The field is sampled over a turn. Admission requires simultaneous
positive projection in every chart for at least one sampled phase.

perspective-trials.jsonl lists fractions in table order. Definition
moves the observer to the enclosing exit. Locked freezes relative
motion, cold removes heat, coarse halves the sampling density.
perspective-inference.csv records trial outcomes. The pools reuse
735 blanks and include dictionary exposure. Only 520 pool and blank
combinations contain the correct answer. No external semantic relation,
label-based tie breaker or cross-mode vote enters the decision.

| Observer or control | Unique correct | Unique wrong | Ambiguous | None | Retained / 520 |
| --- | ---: | ---: | ---: | ---: | ---: |
| candidate | 0 | 0 | 1468 | 2 | 292 |
| definition | 0 | 0 | 1468 | 2 | 271 |
| locked | 0 | 58 | 786 | 626 | 66 |
| cold | 0 | 0 | 1468 | 2 | 294 |
| coarse | 0 | 0 | 1468 | 2 | 292 |

Across 112,947 proposals, 109 lacked comparison operands. Candidate
admitted 67,829. Moving to definition changed 52,878 decisions, locking
motion changed 51,992 and removing heat changed 14,468. Halving sample
density changed 284 decisions despite identical blank totals.

hmmm — Every supported blank remained ambiguous. In a separate
descriptive check of 520 available answers, the candidate-view correct
answer had strictly greatest overlap just 9 times and tied for greatest
12 times. Its mean overlap fraction was 0.00895 below the within-pool
mean of alternatives. Overlap duration did not choose the answer.

### Nested free rotation

With the grids extra and the same complete v3 heat projection, run

```sh
OPENBLAS_NUM_THREADS=1 python -m english_gonol.swept_inference english.db heat --nested --workers 7
OPENBLAS_NUM_THREADS=1 python -m english_gonol.swept_inference english.db heat --coupled --workers 7
```

UCNS #281 composes rotations through each occurrence of a glyph,
spelling, definition, center and star. It also rotates the window and
comparison frames. Coupled freezes those attention joints while the
underlying constituents keep rotating. Native radii determine attachment
size. They impose no speed. Each independent draw supplies a simultaneous
configuration of the whole tree. There is no clock.

The nested and coupled prefixes each produce a trials JSONL and an
inference CSV. Each non-null candidate in the JSONL gives five support
fractions. Candidate and definition use different moving observers on
the same field. Locked uses one all-identity configuration. Cold removes
heat. Coarse keeps alternating draws. Support requires every chart to
project positively at once. Any observed support admits the proposal.
The solver sees native geometry, six-channel heat summed at each
placement, observed span counts and the current attachment. Context
constrains the proposal pool. No answer label, external semantic
relation, learned selector or tie breaker enters the support calculation.

The same 735 blanks occur twice, once per context pool. Dictionary
exposure remains in heat. Coupled below reports its candidate view.

| Mode | Unique correct | Unique wrong | Ambiguous | None | Retained / 520 |
| --- | ---: | ---: | ---: | ---: | ---: |
| candidate | 0 | 0 | 1468 | 2 | 520 |
| definition | 0 | 0 | 1468 | 2 | 520 |
| locked | 0 | 36 | 871 | 563 | 107 |
| cold | 0 | 0 | 1468 | 2 | 520 |
| coarse | 0 | 0 | 1468 | 2 | 512 |
| coupled | 0 | 0 | 1468 | 2 | 520 |

Of 112,947 proposals, 109 lacked a local operand. Candidate accepted
112,765 of 112,838 eligible proposals. Changing observer changed 99,602
fractions and 156 decisions. Locking only attention joints changed
102,142 fractions and 150 decisions. Halving draws from 128 to 64
changed 2,152 decisions. Relative to the prior winding run, 45,030
decisions changed. That comparison changes both motion and construction.

Among 520 trials with the answer present, correct answers averaged
6.4754% support versus a mean of 6.3431% for within-trial alternatives.
Correct answers exceeded that trial mean in 268 cases. This descriptive
check did not select a candidate. On 96 sampled proposals, changing seed
changed 80 fractions and no decisions. All 96 also passed at 512 draws.

hmmm — Any sampled overlap admitted nearly everything. No supported
blank resolved uniquely. Retention alone cannot demonstrate inference.

### Native source binding for swept inference

Every swept invocation now requires the original v3 lexical database in
addition to the heat directory. The solver reads and validates its actual
native centered frames, then compares the selected heat projection against
those frames; CSV surface labels do not supply the solver's geometry.
Missing requested definition or center heat is an error, not zero heat.
The previous reported experiments retain their original implementation and
are not evidence for this repaired input boundary.

The registered-ray module is available with the grids extra pinned to UCNS
`30ea3d687e637a97f6d912e63bde1188c9c5c326`. It is a separate polar ablation,
not a combined heat, spin, or interference experiment. No semantic sufficiency
or coherent three-carrier inference is established by that ablation.

### Current full-native English inference (candidate)

The no-mode `swept_inference` CLI now dispatches to
`english_gonol.complete_run`, whose selector is
`english_gonol.complete_inference`. Its primary construction retains all native
coordinates and couples zero-scale, octave, reciprocal, exact-ray and near-ray
fields before support. It requires the resulting static support through the
window, definition, centered star and applicable endpoint contexts. The fourteen
Boolean conditions remain separate measurements. This is a static candidate;
it does not complete a recursive motion law or establish semantic competence.

The default `--heat all` retains six independently constructed temperature
streams and executes the actual [source-context construction](docs/graduation/source-context.md)
as a separately named coupled result. Raw EWT/GUM folders and an explicit positive
record scope per corpus are required. Every stream keeps its own support and
admitted proposals; there is no cross-coordinate sum, vote, conjunction or phase
fusion. Explicit `--heat sum` retains the historical sum control; `--heat
ewt_direct`, `ewt_center`, `ewt_inherited`, `gum_direct`, `gum_center`, or
`gum_inherited` selects one independent projection control. Those controls omit
source coupling and do not take raw-source arguments.

Use the original v3 database and its matching verified heat folder. The first
command measures the largest declared context and records inputs, source hashes,
policy and resource budgets; `--run` requires that same preflight. `owners` keeps
the earliest eligible original gap per owner/shift with every proposal; `all`
keeps every original job. `--job-limit N` explicitly narrows either scope.
`--job-index I` instead selects one original job within that scope, retaining its
complete proposal pool; it cannot be combined with `--job-limit`.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m english_gonol.swept_inference scoped.db heat --workers 1 --scope owners --job-limit 1 --ewt raw-ewt --gum raw-gum --records-per-corpus 1
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m english_gonol.swept_inference scoped.db heat --workers 1 --scope owners --job-limit 1 --ewt raw-ewt --gum raw-gum --records-per-corpus 1 --run
```

`--policy` accepts `all`, `none`, or comma-separated metric names; `--rule`
accepts `available` or `nonzero`. The default separate directory is
`heat/complete-native`; `--output` selects another. Each independent temperature
checkpoints all proposal masks and the original seventeen diagnostic widths plus
static `complete_primary` (0 or 1). Source-context outcomes remain separate.
Every native projection and source join retains a complete typed manifest and
compressed numerical arrays. The preflight measures both lexical and source-join
geometry, serialization memory and record sizes. Declared memory/output budgets
and a disk reserve must pass before execution; exhausted storage leaves an
incomplete run. Prior records never provide admission. Answers are consulted only after every prediction
is checkpointed. See the [complete-native API and contract](docs/graduation/complete-native-inference.md).
The current structured Python API is `complete_run.experiment`.
`complete_inference.select` is an explicit projection primitive: choose
`channel=0` through `5`, or `channel=None` for the historical sum control.
The existing `swept_inference.experiment` Python API
retains its original default only for historical compatibility.

### Historical recursive English controls

Explicit `--coherent` or `--historical` runs the preceding recursive signed-field
profile and its original output names. The complete spinning, six-vector,
SPACE, nested and other controls remain available through their explicit flags;
none silently replaces the current five-channel primary. Layout seeds and
`--aggregate-only` require an explicit historical profile. These controls
construct the same recovered native occurrences
on three carriers. The 235-position frequency-even default is unchanged.
The other two have the same non-SPACE characters ranked by descending combined
EWT and written GUM frequency (UTF-8 byte order breaks ties), clockwise and
widdershins from SPACE. An out-of-inventory scalar retains its exact scalar
turn in each view. Native inverse, not source labels, transports every
interior; the heat observations refer to the same original occurrences.

```sh
python -m english_gonol --clockwise "e të"
python -m english_gonol --widdershins "e të"
# original full DB, or build the exact 20-owner source scope (not the full DB):
python -m english_gonol.lexical_grid english-wordnet/src/yaml scoped.db --targets halve half thermometer temperature ice water bank money dog animal tree plant river stream walk run book read sun light
OPENBLAS_NUM_THREADS=1 python -m english_gonol.swept_inference scoped.db heat --coherent --workers 1
OPENBLAS_NUM_THREADS=1 python -m english_gonol.swept_inference scoped.db heat --coherent --layout-seed 0 --workers 1
OPENBLAS_NUM_THREADS=1 python -m english_gonol.swept_inference scoped.db heat --coherent --layout-seed 1 --workers 1
```

All modes read the stored native frames; the input heat projection must
agree, including definition multiplicities. The coherent mode uses the same
128 simultaneous occurrence-local SPACE rotation draws plus one locked
configuration, with no time or winding rate. The field is transported through
the native attachments. Each ray contributes its transverse moment.
Both quadratures survive until the three carrier fields are added.
The signed-scale candidate adds the forward and reciprocal quarter-turn
per dyadic octave components at equal gain **before** support. This is a
nested radius-transport candidate; it is not the earlier harmonic lane's
candidate-depth phase offset or a new canonical physical law.

Two more channels retain locally coincident and near polar ray contributions
relative to the frame's exit (one slot cone = 1/235 turn). Rotated polar rays
use actual SPACE-axis rotations. Numerical moving coincidence and near
incidence are separate. These channels propagate through the same native
attachments; they are directional diagnostics, not scores that gate the full
signed field. They do not establish affine intersections in full hyperspace.

The explicit coherent profile output `coherent-trials.jsonl` lists lanes signed, definition,
locked, cold, coarse, angular (no log), log, reciprocal, incident, near,
even, clockwise, widdershins, joint (intersection after per-view support).
This historical profile also emits `coherent-vectors.jsonl` (or the corresponding
control prefix). It retains the six native exposure coordinates (EWT and GUM
direct, center and inherited) and the earlier canonical SPACE interval
operation (full, cold, untransported) on the same masked operands.
The aggregate file and existing modes retain their prior semantics. The
SPACE reference is canonical even for randomized coherent runs. No
cross-coordinate score or new coupling is imposed. Use `--aggregate-only`
in a separate output directory for the previous computation budget.
The expanded run requires six additional sweeps and a SPACE interval
measurement per proposal; preflight resources before full replay.
See the [fidelity application](docs/graduation/fidelity-under-tension.md).

An opt-in [native source-context comparison](docs/graduation/source-context.md)
retains actual corpus occurrences and compares both complete source and lexical
wholes through a shared geometric occurrence. Its native producer computes
support from the transported candidate SPACE observer. The declared bounded
CLI run preserves all historical heat and inference paths; it does not claim
full-corpus semantic qualification.

All support is positive common real projection after interference except
the named single-view and late-intersection ablations. Multiple proposals
remain unresolved. The answer is used only to report the outcome, never to
select it. The randomized controls use paired, within-frequency-rank
permutations in groups of ten across all three layouts. The fixed answer
pools, corpus observations and rotor draws do not change. Two seeds are a
bounded comparison, not a significance estimate. The historical standalone
ray ranker is a separate polar diagnostic, not part of these inference
path. No new external semantic relationship or scoring operator is used.

The historical experiments and their negative results remain as recorded;
new results must be bound to the exact new execution and source scope.

The [recursive heat and geometry repair](docs/graduation/recursive-heat-repair.md)
records the complete native rebuild, inherited primitive heat conservation,
paired three-carrier rerun, nested replay repair and Mermaid export coverage.
