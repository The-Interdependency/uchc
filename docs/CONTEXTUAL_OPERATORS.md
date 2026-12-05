# Operators in a declared notation

Use `uchc-operators` or import `resolve` and `answer` from `uchc_operators`.
A caller supplies the profile that governs the expression, for example from a
declared formula field. The reading keeps the original text, typed bindings and
every recognized operator's spelling, fixity and half-open Unicode scalar span.
For a native UCHC text, `resolve_closed` first replays the original scalar-text
construction and binds the reading to its receipt. This is a UCHC interpretation
of supplied occurrences. UCNS owns the geometry of the original construction.

## Read and answer

```sh
uchc-operators '0 < x ∧ x ≤ 10' --profile rational --bindings '{"x":"7/2"}'
uchc-operators 'p ⇒ q' --profile boolean --bindings '{"p":false}'
uchc-operators --definitions rational
```

With no declared profile, the resolver asks which notation governs the
expression. Known operand types narrow its choices. With a selected profile it
asks for the first missing value that affects evaluation. Give an answer to the
saved reading to preserve the expression, prior bindings and selected profile.

```python
from uchc_operators import answer, replay, resolve

reading = resolve("a ^ b")
assert reading["question"]["span"] == [2, 3]
numeric = answer(answer(answer(reading, "rational"), 2), 3)
logical = answer(answer(answer(reading, "boolean"), True), True)
assert numeric["value"] == "8"
assert logical["value"] is False
assert replay(numeric) == numeric
```

From a shell, save the JSON reading and run
`uchc-operators --answer reading.json --value '"boolean"'`. Answer a Boolean
operand with `--value true`, an integer with `--value 3`, and an exact fraction
with `--value '"1/3"'`. A single-profile confirmation also accepts JSON
`true`. Unknown notation with no profile produces a question at its occurrence.
If an explicit profile lacks a required operation, the reading reports
`unsupported`. The command exits 0 for evaluation or catalog output, 2 for a
pending question, and 1 for a refused or unsuccessful evaluation.

## Version 1 definitions

`--definitions rational` and `--definitions boolean` return the authoritative
catalog for the selected profile. Each entry specifies its meaning, accepted
spellings, operand count and types, result type, prefix or infix position,
precedence, associativity, evaluation order, domain conditions and limits.

| Profile | Operands and operations |
| --- | --- |
| `rational` | Exact integers, decimals and fractions. Unary signs, addition, subtraction, multiplication, exact division, floor division, remainder, integer powers and six numerical comparisons. Comparisons can feed Boolean connectives within the same expression. |
| `boolean` | Two truth values. Negation, conjunction, exclusive-or, disjunction, material implication, equivalence, equality and inequality. |

In rational notation `^` means power. In Boolean notation it means exclusive-or.
A prefix minus binds below power, so `-2^2` is −4. Powers and implication group
to the right. Parentheses select grouping. Write compound comparisons as
`0 < x ∧ x ≤ 10`. A second ungrouped comparison is rejected in this grammar.
Conjunction, disjunction and implication short-circuit after static checking.
Known type errors in either branch are invalid. An unneeded unresolved name
creates no value question. Names are case sensitive and retain their original
Unicode spelling. The truth literals are `true`, `false`, `True`, and `False`.

Rational bindings accept JSON integers or quoted exact decimal/fraction strings.
Boolean bindings require actual JSON truth values. Results use reduced fraction
strings (including integer strings) or JSON booleans. A root name in the
rational profile may denote either a number or a proposition. Operand roles
determine the required type everywhere else. Floor division rounds downward.
Remainder uses that same quotient. Every zeroth power equals the empty product
1 in this profile. Division by zero and zero to a negative power are undefined.
Fractional exponents are outside the integer-power rule.

| Status | Meaning |
| --- | --- |
| `evaluated` | `value` contains the result. |
| `needs_context` | `question` identifies a field, a source span, the question and any enumerated choices. |
| `unsupported` | No admitted definition in the supplied profile covers the operation or operand domain. |
| `invalid` | Syntax or supplied types contradict the declared notation. |
| `undefined` | The operation is defined on this type but has no value at the supplied operands. |
| `limit` | A versioned expression or value bound was exceeded. |

Version 1 admits up to 4096 source scalars, 256 tokens, and a parse/tree depth of
64. Each reduced numerator and denominator is limited to 4096 bits. The API
accepts at most 256 bindings with text names and Boolean, integer or string
values. Malformed or oversized API envelopes raise a descriptive exception.
Syntax checks cover the complete expression before value evaluation. Short
circuiting applies to value demand, including undefined arithmetic on an unused
branch. Profiles are scoped to exact rationals and classical two-valued logic.

## Closed source and replay

Use the optional `halving` extra or provide the exact UCNS source checkout used
by `uchc_halving`. A single closed text supplies an unambiguous occurrence
sequence, including its spaces. A nested sequence requires an explicit decision
about token boundaries before it can be read as an expression.

```python
from uchc_halving import construct_text, closed_record
from uchc_operators import resolve_closed, replay

packet = closed_record(construct_text("7 ÷ 2", source="example:formula"))
reading = resolve_closed(packet, profile="rational")
assert reading["value"] == "7/2"
assert replay(reading, construction=packet) == reading
```

The CLI accepts `--closed packet.json` and `--replay reading.json`; supply both
for a reading bound to a construction. Replay checks the complete typed JSON
record. A closed reading also requires the original constructor receipt.
A verified reading establishes consistency with the supplied source and profile.

**hmmm** — A new notation such as modular arithmetic, quantified logic or matrix
algebra requires its own operand domains, operator definitions and independent
behavioral witnesses. A surrounding document must identify which spans use that
notation before passing them to the resolver.
