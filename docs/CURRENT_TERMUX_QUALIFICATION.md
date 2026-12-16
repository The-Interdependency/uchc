# Current Termux package qualification

The maintained package-completeness workflow qualifies each newly built UCHC
wheel and source archive against the complete declared source inventory at
Termux commit `b5d95474d3feca4e0649c4b5ea88b1b58e45c620` (tree
`9fd5749a0c4ab6415ddfd29d62913005c81efdfe`). It uses the installed public UCHC
construct/replay APIs, in isolated Python processes.

| Language | Files | Source and recovered bytes |
| --- | ---: | ---: |
| Java | 205 | 2,168,386 |
| C | 2 | 7,918 |
| C++ | 1 | 23,983 |
| **Total** | **208** | **2,200,287** |

## Ownership and exact inputs

The [work graph](work-graphs/current-termux-qualification-v1.json) identifies the
producer baseline, Stack consumer, UCNS geometry, Termux source and operating
doctrine. Stack owns the aggregate qualification and unchanged fixed native
witness helpers. UCHC owns the packaged language implementation. Termux owns the
application source. Qualification does not transfer semantic, measurement or
proof authority.

The workflow uses Stack's `integration/uchc/termux_corpus/qualify.py` at the exact
Stack commit in the work graph. Its immutable contract requires every selected
Git path, mode, blob identity, length and digest to agree before construction.
Every original source byte must be recovered independently. A missing file,
extra selected file, refusal or different recovered result fails the whole run.

## A maintained candidate gate

Each build generates the producer's complete runtime manifest, builds both
archives and installs them into separate clean environments. The aggregate
runner receives all three explicit candidate inputs:

```text
--candidate-manifest evidence/source-manifest.json
--candidate-source source
--candidate-commit <full checked-out source commit>
```

The runner verifies the manifest against the exact source Git objects and the
package-owned module mapping, then checks installed runtime files, RECORD
digests, actual import locations and archive origin. Rebuilt archive hashes
are recorded as candidate provenance; they do not replace the original a11
release hashes. The complete wheel and source-archive qualification payloads
must compare equal.

The existing source-package tests and CLI checks remain the candidate's package
tests. The Stack integration's frozen-a11 installation tests apply to that
bootstrap version and are not used as version-independent candidate assertions.

## Native behavior and retained evidence

The full gate also requires the fixed Java width and C/JNI bootstrap witnesses.
Both recover the original and deliberately defective source through UCHC before
execution. The unchanged original must match independently fixed expectations;
the boundary and shifted-copy defects must produce their expected disagreements.
The host provides JDK 21, its Linux JNI headers and a C compiler. Missing native
prerequisites fail the run.

The package-completeness artifact retains `termux-current-wheel.json` and
`termux-current-sdist.json`, including every file receipt, both native witnesses,
full source/package identities and payload hashes. Older language-specific
corpus receipts keep their historical identities; they are not overwritten or
presented as current qualification.

Release qualification separately runs the same pinned consumer on the original
locked a11 archives, and compares all observations with the accepted candidate
qualification before publishing those original archives.

## Rollback

Revert the workflow and this scoped work graph together if the aggregate gate
must be removed. Restore dependent release prerequisites coherently; do not
silently substitute a partial historical corpus for an accepted current result.

## hmmm

Exact physical recovery and the two fixed native witnesses do not establish
whole Android application behavior or native C++ execution. Future Termux source
updates require a new explicit inventory and qualification. Distribution
publication and consumer adoption have their own exact-artifact gates.
