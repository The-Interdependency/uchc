# ratios: loc_comments=108:9 imports_exports=11:2 calls_definitions=72:8
# === CHECKS ===
# id: rust2021_source_record_check
#   proves: rust_physical_unicode_replay
#   call: self::SourceTests.test_glyphs_and_exact_replay
# id: rust2021_source_input_check
#   proves: rust2021_source_input
#   call: self::SourceTests.test_bom_single_pass_crlf_and_shebang_origins
# === END CHECKS ===
"""Physical and translated Rust source, native geometry and receipt verification."""
from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
from fractions import Fraction
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from rust_gonol import construct, replay, translated_text
from rust_gonol.__main__ import main


def build(raw):
    return construct(raw, source_id="sample.rs")


class SourceTests(unittest.TestCase):
    def test_glyphs_and_exact_replay(self):
        text = "\ufeff// ë e\u0308 🦀\nfn f(){}\r\n"
        raw = text.encode()
        record = build(raw)
        self.assertEqual(record["occurrences"], list(map(ord, text)))
        self.assertEqual(record["source_sha256"], sha256(raw).hexdigest())
        self.assertEqual(record["input_bytes"], len(raw))
        for char in set(text):
            glyph = record["glyphs"][str(ord(char))]
            self.assertEqual(bytes.fromhex(glyph["utf32be"]), char.encode("utf-32be"))
            self.assertEqual(bytes.fromhex(glyph["utf8"]), char.encode("utf-8"))
            self.assertEqual(Fraction(*glyph["turn"]), Fraction((ord(char)-32) % 0x110000, 0x110000))
        self.assertEqual(replay(record, original=raw), raw)
        self.assertEqual(replay(build(b"")), b"")
        self.assertNotEqual(record["receipt"], construct(raw, source_id="different.rs")["receipt"])

    def test_bom_single_pass_crlf_and_shebang_origins(self):
        raw = "\ufeff#!/bin/rust\r\na\r\r\n\nb\r🦀".encode()
        record = build(raw)
        self.assertEqual(translated_text(record), "a\r\n\nb\r🦀")
        self.assertEqual(record["translation"], {
            "bom_span": [0, 1], "shebang_span": [1, 14],
            "units": [[97, 14, 15], [13, 15, 16], [10, 16, 18], [10, 18, 19],
                      [98, 19, 20], [13, 20, 21], [0x1f980, 21, 22]]})
        self.assertEqual(replay(record), raw)
        self.assertEqual(translated_text(build("\ufeff\ufeff#!x\n".encode())), "\ufeff#!x\n")

    def test_shebang_vs_inner_attributes(self):
        preserved = [
            "#![allow(dead_code)]", "#! \t \n[allow(unused)]", "#!\u200e[allow(x)]",
            "#! /**/ /* /* nested */ */ [x]", "#! /***/ [x]", "#! //// ordinary\n[x]"]
        removed = ["#!/usr/bin/env rustx", "#! /// doc\n[x]", "#! /** doc */ [x]",
                   "#! /*! doc */ [x]", "#!//! doc\n[x]", "#!/* unfinished", "#!\u00a0[x]"]
        for source in preserved:
            with self.subTest(source=source):
                self.assertEqual(translated_text(build(source.encode())), source)
        for source in removed:
            with self.subTest(source=source):
                self.assertEqual(translated_text(build(source.encode())), source.partition("\n")[2])
        for source in ("\n#!x", " #!x", "x\ufeff", "\ufeff\ufeff"):
            with self.subTest(source=source):
                expected = source.removeprefix("\ufeff")
                self.assertEqual(translated_text(build(source.encode())), expected)

    def test_replay_rejects_resealed_geometry_and_false_original(self):
        record = build("x\r\n🦀".encode())
        for mutate in (
            lambda r: r["glyphs"]["120"].update(turn=[0, 1]),
            lambda r: r["translation"]["units"][1].__setitem__(2, 2),
            lambda r: r["translation"]["units"][0].__setitem__(1, False),
            lambda r: r["glyphs"]["120"].update(utf32be="00000079"),
            lambda r: r.update(source_sha256="00" * 32),
            lambda r: r["occurrences"].reverse(),
        ):
            with self.subTest(mutate=mutate):
                corrupted = deepcopy(record)
                mutate(corrupted)
                del corrupted["receipt"]
                wire = json.dumps(corrupted, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
                corrupted["receipt"] = sha256(wire.encode("ascii")).hexdigest()
                with self.assertRaises(ValueError):
                    replay(corrupted)
        with self.assertRaises(ValueError):
            replay(record, original=b"x")

    def test_invalid_input_keeps_its_failure(self):
        for raw in (b"\xff", b"\xed\xa0\x80", b"\xc0\x80", b"\xf0\x9f"):
            with self.subTest(raw=raw), self.assertRaises(UnicodeDecodeError):
                build(raw)
        for raw, identity, bindings in ((b"", "", False), (bytearray(), "x", False), (b"", "x", 1)):
            with self.subTest(identity=identity), self.assertRaises(ValueError):
                construct(raw, source_id=identity, bindings=bindings)

    def test_cli_verifies_recovers_and_refuses_ambiguous_records(self):
        raw = b"pub fn value() -> u32 { 9 }\r\n"
        with TemporaryDirectory() as tmp, redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            root = Path(tmp)
            source, artifact, copy = [str(root / f) for f in ("x.rs", "x.json", "copy.rs")]
            Path(source).write_bytes(raw)
            main(["build", source, artifact, "--bindings"])
            wire = Path(artifact).read_text()
            self.assertEqual(json.loads(wire)["u32_function"]["return_value"], 9)
            main(["verify", artifact, "--original", source])
            main(["recover", artifact, copy])
            self.assertEqual(Path(copy).read_bytes(), raw)
            with self.assertRaises(SystemExit):
                main(["build", source, artifact])
            with self.assertRaises(SystemExit):
                main(["recover", artifact, source])
            self.assertEqual(Path(artifact).read_text(), wire)
            self.assertEqual(Path(source).read_bytes(), raw)
            Path(copy).unlink()
            for field in ("source_sha256", "return_value"):
                key = json.dumps(field) + ":"
                Path(artifact).write_text(wire.replace(key, key + "false," + key, 1))
                for args in (["verify", artifact], ["recover", artifact, copy]):
                    with self.subTest(field=field, command=args[0]), self.assertRaises(SystemExit):
                        main(args)
                    self.assertFalse(Path(copy).exists())
# ratios: loc_comments=108:9 imports_exports=11:2 calls_definitions=72:8
