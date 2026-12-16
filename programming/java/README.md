# Java SE 21 source and integer methods

Source format v2 recovers UTF-8 from ordered exact UCNS bearings. Rebuild v1 files from original source before upgrading. Source hashes check bytes only. Use an independent original to check provenance.

The Java profile constructs UTF-8 Java files from native UCNS glyphs, retains Java's UTF-16 translation and can close a small integer method as an ordinal UCHC graph. The source, translated input and selected method semantics are distinct views of the same occurrences. The original Java implementation came from the Stack forge. The [package inventory](../../docs/package-extraction.json) pins the exact source commit.

## Construct and replay

With Python 3.12 or later, install the Java extra from a checkout of this revision of UCHC, or from its candidate wheel:

```sh
python -m pip install '.[java]'
python -m java_gonol build Example.java Example.uchc.json
python -m java_gonol verify Example.uchc.json --original Example.java
python -m java_gonol recover Example.uchc.json recovered.java
```

Use `--source-id` for a portable identity (the input basename is the default). Both output commands require fresh destination paths. The physical constructor accepts any well-formed UTF-8 source. Recovering from its ordered glyph occurrences rechecks the source digest and all derived fields. `replay(record, original=...)` additionally ties the record to independent source bytes.

Each physical scalar indexes its native UCNS glyph, UTF-32BE bytes and exact bearing. Java processes Unicode escapes before recognizing comments and tokens. The translation records each resulting UTF-16 code unit with its half-open physical scalar span and maps CR, LF and CRLF to a single newline. A literal supplementary character has two logical units sharing one scalar span. Two escaped surrogate halves retain two separate source spans. An eligible malformed escape carries a diagnostic while the physical view still replays. The verified `java_gonol.translated_text(record)` API requires a successful translation. [Java SE 21 lexical structure](https://docs.oracle.com/javase/specs/jls/se21/html/jls-3.html).

## Close a method

```java
class Example {
    static int measure() {
        int width = 2147483647;
        { int step = 1; width = width + step; }
        return width;
    }
}
```

Build with `--bindings` and inspect `int_method.return_value` for **−2147483648**. The profile accepts a single class with one static parameterless `int` method, nested blocks, initialized `int` locals, assignments, decimal integer literals, addition and a final return. `public` is optional on the class and method. Reads resolve to the declaration and most recent write, overlapping local declarations are refused, and disjoint blocks may reuse a name. Tokens carry the source spans of their translated spelling. Tokens, statements, blocks, the method and class close through the native ordinal-halving constructor. The profile restricts names to an ASCII identifier subset and refuses unsupported syntax.

## Qualification

From a source checkout, `python -m unittest discover -s programming/java/tests -v` exercises the installed candidate, including the Java compiler and JVM witnesses when a Java 21 JDK is available. The [forge qualification](https://github.com/The-Interdependency/stack/tree/main/research/java-gonol) reproduces the whole-corpus receipt and the independent Termux behavior check.

The historical v1 full-corpus receipt covers 197 files, 2,035,895 original bytes and 2,035,513 physical scalar occurrences. Its manifest digest binds the path, Git blob, source SHA-256 and construct receipt of every file in Git tree order. The separate JVM witness compiles a fixed recovered Termux class and checks a seeded behavior change. The original Termux `WcWidth` passed 340 width observations and three count checks. Changing the upper bound from `<` to `<=` gave U+00A0 zero width instead of one through both overloads. The other Termux files qualify for source replay only.

One Java compiler edge remains visible. With the physical spelling `\uD800\\u0061`, this profile preserves the isolated high surrogate followed by two literal backslashes and `u0061`, applying JLS §3.3 eligibility. OpenJDK 21.0.13.1's input reader instead produced the high surrogate, a backslash and `a`. UCHC still recovers the original source bytes.

**hmmm** — General Java name resolution, type checking, object execution, JVM bytecode and Android/JNI behavior require further profiles and independent witnesses.
