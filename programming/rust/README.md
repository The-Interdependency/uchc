# Rust 2021 source and u32 functions

Source format v2 recovers UTF-8 from ordered exact UCNS bearings. Rebuild v1 files from original source before upgrading. Source hashes check bytes only. Use an independent original to check provenance.

Install the Rust language extra from this checkout with Python 3.12 or later.

```sh
python -m pip install '.[rust]'
python -m rust_gonol build sample.rs sample.uchc.json
python -m rust_gonol verify sample.uchc.json --original sample.rs
python -m rust_gonol recover sample.uchc.json recovered.rs
```

The construction retains the original UTF-8 bytes through ordered UCNS glyphs
and tracks where each normalized Rust input character came from.

Save the following as `sample.rs` and add `--bindings` to the build command
to construct the function with native UCHC ordinal halving. Local bindings
distinguish shadowing from assignment. The explicitly wrapping addition
produces one in `u32_function.return_value`.

```rust
pub fn value() -> u32 {
    let mut x: u32 = 4294967295;
    x = x.wrapping_add(2);
    x
}
```

The [extraction inventory](../../docs/package-extraction.json) pins every
runtime and test file. The [Stack forge](https://github.com/The-Interdependency/stack/tree/main/research/rust-gonol)
holds the language profile and compiler witnesses. All four Rust files in the
pinned unicode-width corpus replay exactly (1,522,294 bytes). The compiled
library matched 352 character- and string-width observations. A changed table
boundary produced the expected disagreement at U+00A0.

A separate host C ABI probe links fixed wrappers around C and Rust functions
recovered by the installed package. Both UCHC evaluations and the native
executable returned `[0, 0]` for the original functions and `[0, 1]` after
changing the Rust addition.
Run the domain tests with an installed Rust extra and the `rustc` compiler.

```sh
python -m unittest discover -s programming/rust/tests -v
```

**hmmm** — General ownership and borrowing, type inference, macros, and
execution outside the admitted u32 profile remain open.
