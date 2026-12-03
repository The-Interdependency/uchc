# ratios: loc_comments=123:7 imports_exports=9:3 calls_definitions=69:9
# === CHECKS ===
# id: rust2021_u32_function_check
#   proves: rust2021_u32_bindings
#   call: self::BindingTests.test_rustc_observations_on_recovered_fixed_programs
#   requires: Python 3.12, pinned native inputs and a rustc supporting edition 2021
# === END CHECKS ===
"""Qualified local semantics; only these authored Rust programs go to rustc."""
from copy import deepcopy
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest

from rust_gonol import construct, replay
from uchc_halving import replay_closed


def program(body):
    return ("pub fn value() -> u32 { " + body + " }").encode()


def build(raw):
    return construct(raw, source_id="probe.rs", bindings=True)


class BindingTests(unittest.TestCase):
    def test_shadowing_reaching_writes_and_native_frames(self):
        body = ("let mut x: u32 = 1; { let x: u32 = x.wrapping_add(2); "
                "let x: u32 = x.wrapping_add(x); } x = x.wrapping_add(8); "
                "let x: u32 = x.wrapping_add(1); x")
        raw = program(body)
        record = build(raw)
        function = record["u32_function"]
        outer, inner1, inner2, after, shadow, tail = function["events"]
        self.assertEqual([event["value"] for event in function["events"]], [1, 3, 6, 9, 10, 10])
        self.assertNotEqual(outer["scope"], inner1["scope"])
        for event, declaration, write in [
            (inner1, outer, outer), (inner2, inner1, inner1),
            (after, outer, outer), (shadow, outer, after), (tail, shadow, shadow),
        ]:
            self.assertEqual([(r["declaration"], r["write"]) for r in event["reads"]],
                             [(declaration["target"], write["target"])] * len(event["reads"]))
            self.assertTrue(event["reads"])
        self.assertEqual(len(inner2["reads"]), 2)
        self.assertEqual(function["return_value"], 10)
        closed = replay_closed(function["closed"])
        self.assertEqual("".join(closed.recover()), raw.decode().replace(" ", ""))
        self.assertEqual(replay(record, original=raw), raw)

    def test_comments_spans_and_unsigned_wrap(self):
        raw = ("\ufeff#!/example\r\npub fn value() -> u32 { /* a /*b*/ c */ let x: u32 = 4294967295; "
               "// 🦀\r\nx.wrapping_add(1).wrapping_add(4) }").encode()
        record = build(raw)
        function = record["u32_function"]
        self.assertEqual(function["return_value"], 4)
        read = function["events"][-1]["reads"][0]
        start, end = function["token_spans"][read["token"]][0]
        self.assertEqual(raw.decode()[start:end], "x")
        self.assertEqual(replay(record), raw)

    def test_constructor_patterns_and_same_named_function(self):
        for name in ("None", "Some", "Ok", "Err"):
            body = f"let {name}: u32 = 1; {name}"
            with self.subTest(name=name):
                with self.assertRaisesRegex(ValueError, "variant in binding pattern"):
                    build(program(body))
                own_item = program(body).replace(b"fn value", b"fn " + name.encode())
                self.assertEqual(build(own_item)["u32_function"]["return_value"], 1)
        self.assertEqual(build(program("let Width: u32 = 9; Width"))["u32_function"]["return_value"], 9)

    def test_corrupt_bindings_and_native_closures_fail_replay(self):
        record = build(program("let mut n: u32 = 1; n = n.wrapping_add(2); n"))
        for alter in (
            lambda f: f["events"][-1]["reads"][0].update(write=0),
            lambda f: f["events"][0].update(mutable=False),
            lambda f: f["token_spans"][0][0].reverse(),
            lambda f: f["closed"]["vectors"].pop("additive_resultant"),
        ):
            corrupted = deepcopy(record)
            alter(corrupted["u32_function"])
            with self.assertRaises(ValueError):
                replay(corrupted)

    def test_refusals_and_physical_only_replay(self):
        for body in ("let x: u32 = x; x", "let x: u32 = 1; x = 2; x", "{let x: u32 = 2;} x",
                     "let x = 4; x", "1.wrapping_add(2)", "4_294_967_296u32", "4294967296",
                     "4u64", "let _ : u32 = 2; 1", "let type: u32 = 2; 1", "true", "1+2",
                     "0;", "let x: u32 = 1;", "{1} 1", "/* unclosed", "//! docs\n0",
                     "// \u202e \n0", "return 0;", "let x: u32 = 0; x.other(1)"):
            raw = program(body)
            with self.subTest(body=body):
                with self.assertRaises(ValueError):
                    build(raw)
                self.assertEqual(replay(construct(raw, source_id="probe.rs")), raw)

    @unittest.skipUnless(os.environ.get("RUSTC") or shutil.which("rustc"), "rustc required for compiler witness")
    def test_rustc_observations_on_recovered_fixed_programs(self):
        compiler = os.environ.get("RUSTC", "rustc")
        cases = [
            ("value", "let mut x: u32 = 4294967295; x = x.wrapping_add(2); x", 1),
            ("value", "let x: u32 = 1; let x: u32 = x.wrapping_add(2); { let x: u32 = 0; } x", 3),
            ("value", "let mut x: u32 = 5; { let y: u32 = x; x = y.wrapping_add(x); } x", 10),
            ("value", "/* a /* b */ c */ 4294967295u32.wrapping_add(1).wrapping_add(7)", 7),
            *((variant, f"let {variant}: u32 = 8; {variant}", 8)
              for variant in ("Some", "None", "Ok", "Err")),
            ("value", "let Width: u32 = 9; Width", 9),
        ]
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            expected = []
            modules = []
            calls = []
            for index, (name, body, number) in enumerate(cases):
                function = program(body).replace(b"fn value", b"fn " + name.encode())
                raw = ("\ufeff#!/usr/bin/env rustx\r\n".encode() + function + b"\r\n")
                record = build(raw)
                (root / f"case{index}.rs").write_bytes(replay(record, original=raw))
                value = record["u32_function"]["return_value"]
                self.assertEqual(value, number)
                expected.append(str(value))
                modules.append(f"mod case{index};")
                calls.append(f'println!("{{}}", case{index}::{name}());')
            harness = "\n".join([*modules, "fn main() {", *calls, "}"])
            (root / "main.rs").write_text(harness)
            subprocess.run([compiler, "--edition=2021", "-C", "overflow-checks=yes",
                            "main.rs", "-o", "witness"], cwd=root, capture_output=True, check=True)
            actual = subprocess.check_output([str(root / "witness")], cwd=root, text=True)
            self.assertEqual(actual.splitlines(), expected)
            variants = ["None", "Some", "Ok", "Err"]
            invalid_bodies = ["let x: u32 = 1; x = 2; x", "{ let x: u32 = 3; } x",
                              *(f"let {name}: u32 = 1; {name}" for name in variants)]
            for index, invalid in enumerate(invalid_bodies):
                bad = program(invalid)
                (root / "invalid.rs").write_bytes(bad)
                failure = subprocess.run([compiler, "--edition=2021", "--crate-type=lib",
                                          "invalid.rs", "-o", f"invalid{index}.rlib"],
                                         cwd=root, capture_output=True)
                self.assertNotEqual(failure.returncode, 0)
                with self.assertRaises(ValueError):
                    build(bad)
# ratios: loc_comments=123:7 imports_exports=9:3 calls_definitions=69:9
