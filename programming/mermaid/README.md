# Mermaid flowchart candidate

Area: UCHC (Stack priority 2). A bounded, source-faithful Mermaid reader
consumes the pinned UCNS Unicode glyph constructor. Physical replay is a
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
record from the native scalar diameters. The projection drops layout,
source formatting and occurrence offsets only, normalizing reciprocal
endpoints and default labels.

Usage from Stack root, with the exact UCNS checkout on disk:

```sh
export PYTHONPATH=/path/to/ucns/src:programming/mermaid
python -m mermaid_gonol construct input.mmd construct.json
python -m mermaid_gonol recover construct.json recovered.mmd
cmp input.mmd recovered.mmd
python -m mermaid_gonol project construct.json projection.json
python -m unittest discover -s programming/mermaid/tests -v
```

Acceptance: byte-exact Unicode/CRLF source replay, directed change
detection, reciprocal equivalence, nested groups, duplicate edges,
layout-independent projection, tamper rejection and unsupported syntax
refusal. Failure of any test rejects the candidate.

hmmm: independent Mermaid parser qualification, closed node/edge/group
gonol geometry, non-flowchart diagrams, MSDMD bidirectional conversion,
EDCM metric integration and release qualification are not yet established.
No rendering coordinates are interpreted as intrinsic distances.
