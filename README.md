# UCHC — Unit Circle Hyperspace Constructs

UCHC is the implementation repository for **Unit Circle Hyperspace Constructs**.

Applications consume UCHC; applications do not define UCHC.

The `0.2.0a11` candidate ships `uchc-operators` and `uchc-mermaid` in the
same wheel. From this checkout, `python -m pip install '.[mermaid]'` also
installs the UCNS dependency for Mermaid construction and replay.

## Mathematical and logical expressions

The operator command evaluates exact rational arithmetic and two-valued logic
under an explicit notation profile. `uchc-operators 'a ^ b'` asks which meaning
of the caret applies. With `--profile rational --bindings '{"a":2,"b":3}'` it
returns 8. In the Boolean profile, two true operands return false. Follow
[operator definitions, answering questions and replay](docs/CONTEXTUAL_OPERATORS.md).

## English punctuation

The 0.2.0a9 candidate recovers grammatical roles from written punctuation.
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
Each Unicode scalar retains its SPACE-relative bearing. A word is an epicycle
relative to its glyphs. A sentence is an epicycle relative to its words.
Each construction carries its ordinal rays and its exact additive resultant.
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
- **METAPAT** owns affixiation semantics where consumed.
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
the implementation owner until UCHC graduation completes. Candidate `0.1.0`
packages its exact runtime and tests; the [extraction inventory](docs/package-extraction.json)
binds them to Stack `ca69c60032a079585ccb89d5cc7aba67f637df55`.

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

The Stack-forged Hilbert candidate consumes this same construction without
altering its receipt. This PR copies no Hilbert implementation. A future migration
must first copy the source and tests from the exact pinned Stack candidate with
provenance, then pass the [migration gates](docs/MIGRATION.md): test and replay
verification, clean build/install, exact-candidate forge verification, release,
released-artifact reconsumption, and the scoped authority-transition receipt.
Stack retains implementation and public-contract authority until those gates
complete.

## License

uchc is licensed under the Functional Source License, Version 1.1, ALv2 Future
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
- Spanish, TypeScript, and Rust admission/construction profiles.

The implementation preserves these boundaries rather than filling them with invented structure.

## Mermaid flowchart candidate

Install with `uchc[mermaid]`. See the [bounded profile](programming/mermaid/README.md). Export a saved UCHC record with `uchc-mermaid export input.json diagram.mmd --view occurrence`. The profile guide lists all 15 supported record/view combinations.
