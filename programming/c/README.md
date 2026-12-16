# C17 source and unsigned integer functions

Source format v2 recovers UTF-8 from ordered exact UCNS bearings. Rebuild v1 files from original source before upgrading. Source hashes check bytes only. Use an independent original to check provenance.

Install the C language extra from this checkout with Python 3.12 or later.

```sh
python -m pip install '.[c]'
python -m c_gonol build example.c example.uchc.json
python -m c_gonol verify example.uchc.json --original example.c
python -m c_gonol recover example.uchc.json recovered.c
```

Every UTF-8 scalar has a native UCNS glyph. UCHC reconstructs the original
bytes from the ordered occurrences. The C17 translation view tracks source
origins through trigraph replacement and backslash-newline splicing.

For the optional 32-bit unsigned function profile, save this source as
`example.c` and add `--bindings` to the build command. The field
`uint_function.return_value` is zero.

```c
unsigned int example(void) {
    unsigned int n = 4294967295U;
    return n + 1U;
}
```

The [extraction inventory](../../docs/package-extraction.json) pins every
runtime and test file. The [Stack forge](https://github.com/The-Interdependency/stack/tree/main/research/c-gonol)
holds the language profile and compiler witnesses. Both C files in the pinned
Termux fork replay exactly (7,918 bytes). On a Linux host, Java called
`TermuxInstaller.getZip` in a JNI library compiled from the recovered C source.
Seven expected prefixes matched. A one-byte shift changed all six nonempty
prefixes.
Run the domain tests with an installed C extra and a C17 compiler.

```sh
python -m unittest discover -s programming/c/tests -v
```

**hmmm** — General preprocessing, declarations, pointers and execution outside
the admitted unsigned function profile remain open.
