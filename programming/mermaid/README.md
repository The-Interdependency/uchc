# Mermaid flowchart candidate

Source format v2 recovers UTF-8 from ordered exact UCNS bearings. Rebuild v1 files from original source before upgrading. Source hashes check bytes only. Use an independent original to check provenance.

Area: UCHC (Stack priority 2). A bounded, source-faithful Mermaid reader
consumes the pinned UCNS Unicode bearing constructor. Physical replay is a
native-glyph construction. The relation projection is a candidate parse,
not a closed higher-order geometry. EDCM may later measure it.

Admitted grammar: graph/flowchart header with TD/TB/BT/LR/RL; one
statement per line; bare ASCII IDs; optional double-quoted square-bracket
labels; --> and <--> edges with optional pipe label; named, nested
subgraphs; line comments. Unsupported or ambiguous statements refuse.
References may occur outside a node's group but cross-scope placement
inside another group refuses. Parallel edges retain multiplicity.
Occurrence spans are Unicode-scalar offsets; edge and group spans include
their complete statement. Receipt verification reconstructs the complete
record from the exact scalar turns. The projection drops layout,
source formatting and occurrence offsets only, normalizing reciprocal
endpoints and default labels.

Install the candidate wheel with its `mermaid` extra. Run `uchc-mermaid --help` to see the four commands.

Acceptance: byte-exact Unicode/CRLF source replay, directed change
detection, reciprocal equivalence, nested groups, duplicate edges,
layout-independent projection, tamper rejection and unsupported syntax
refusal. Failure of any test rejects the candidate.

hmmm: closed node/edge/group gonol geometry, non-flowchart diagrams, MSDMD bidirectional conversion,
EDCM metric integration and public release qualification remain open.
No rendering coordinates are interpreted as intrinsic distances.

## Exporting UCHC records to Mermaid

Use the saved JSON from an owning UCHC constructor. With UCHC and its pinned
UCNS producer installed, the CLI writes a standalone UTF-8 flowchart.

```sh
python -m english_gonol.sentence_relations "The gate between the fields is open." > gate.json
python -m mermaid_gonol export gate.json gate.mmd --view relations
python -m mermaid_gonol export gate.json order.mmd --view occurrence
```

The [gate diagram](https://github.com/The-Interdependency/stack/blob/e09a14c5f5dbeda733f7cc7d42b6f56e636bb2b2/research/mermaid-gonol/examples/gate.mmd) displays separate edges for state,
location between the fields, and the unresolved relations. A source-bound
sentence requires the same field directory through `--field DIR`.

| Source record | Supported views |
|---|---|
| English sentence relations | occurrence, relations |
| English punctuation | occurrence, relations, containment |
| Ordinal halving, including saved CLI output | occurrence, affixiation, containment |
| Rust 2021 scoped u32 function | occurrence, dependencies, execution-order, containment |
| Mermaid flowchart | occurrence, relations, containment |

Occurrence follows the profile's unit. English uses source segments, ordinal
halving expands participant slots to glyphs, Rust uses tokens, and a flowchart
uses node-ID mentions. A view selects one relationship. Containment uses named
edges to show nesting. Rust execution order follows the evaluator's recorded
events. Repeated uses of the same closed interior have distinct occurrence
paths. An ordinal occurrence diagram with up to 4,096 glyphs exports immediately. For
larger diagrams the terminal shows the exact glyph count. Answer `y` or `yes`
to export every occurrence. Enter, EOF and other answers cancel the export
and preserve any existing output file. For unattended export, pass `--yes`:

```sh
uchc-mermaid export large.json large.mmd --view occurrence --yes
```

Python callers can pass `confirm_large=True` or a callback that receives the
exact count and returns `True` to proceed. Diagram spacing and rendering
capacity depend on the viewer.

English ordinal CLI envelopes from the frequency-even, clockwise and widdershins
carriers support occurrence, affixiation and containment views. Export verifies
the complete declared carrier metadata and replays the native local-ray packet,
including child-local radii and attached directions. Historical origin-product
envelopes remain readable in their original restricted geometry.

The public Python function is `mermaid_gonol.exporter.export_mermaid(record, view)`.
Every export replays its source through the owning module. Unsupported views
and profiles raise a descriptive error. Source characters that can act as
Mermaid syntax, controls, literal tildes and layout-sensitive spaces appear as
`~HEX~` in labels. The CLI commits the diagram only after successful export.

Upstream Mermaid rendering is qualified by the [Stack reproducer](https://github.com/The-Interdependency/stack/blob/e09a14c5f5dbeda733f7cc7d42b6f56e636bb2b2/research/mermaid-gonol/qualify_renderer.py).
