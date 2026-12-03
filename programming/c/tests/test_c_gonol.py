# ratios: loc_comments=133:9 imports_exports=13:2 calls_definitions=80:9
# === CHECKS ===
# id: c17_physical_source_check
#   proves: c17_physical_unicode_replay
#   call: self::CSourceTests.test_native_scalars_and_physical_replay
# id: c17_phase_check
#   proves: c17_source_phases
#   call: self::CSourceTests.test_preprocessor_witness
# === END CHECKS ===
"""C physical recovery, phase order, provenance, and CLI failure behavior."""
from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
from fractions import Fraction
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest

from c_gonol import construct, phase2_text, replay
from c_gonol.__main__ import main


def build(data):
    return construct(data, source_id="fixture.c")


class CSourceTests(unittest.TestCase):
    def test_native_scalars_and_physical_replay(self):
        text = "\ufeff/* ë e\u0308 🐍 */\r\n\t\n"
        raw = text.encode("utf-8")
        record = build(raw)
        self.assertEqual(record["occurrences"], list(map(ord, text)))
        self.assertEqual(record["source_sha256"], sha256(raw).hexdigest())
        self.assertEqual(len(record["glyphs"]), len(set(text)))
        for ch in set(text):
            entry = record["glyphs"][str(ord(ch))]
            turn = Fraction((ord(ch) - 32) % 0x110000, 0x110000)
            self.assertEqual(entry["turn"], [turn.numerator, turn.denominator])
            self.assertEqual(entry["utf8"], ch.encode().hex())
            self.assertEqual(entry["utf32be"], ch.encode("utf-32-be").hex())
        self.assertEqual(replay(record, original=raw), raw)
        self.assertIsNone(record["uint_function"])
        self.assertEqual(phase2_text(record), "/* ë e\u0308 🐍 */\n\t\n")
        self.assertNotEqual(build("ë\n".encode())["receipt"], build("e\u0308\n".encode())["receipt"])
        self.assertNotEqual(construct(raw, source_id="other.c")["receipt"], record["receipt"])

    def test_trigraphs_splices_and_origins(self):
        raw = b"??= ??' ??( ??) ??! ??< ??> ??- ??/x\r\n"
        self.assertEqual(phase2_text(build(raw)), "# ^ [ ] | { } ~ \\x\n")
        text = "\ufeffA??/\r\nB??<λ\\\nC\r"
        record = build(text.encode())
        self.assertEqual(phase2_text(record), "AB{λC\n")
        self.assertEqual(record["phase2"]["segments"], [
            ["bom", 0, 1], ["copy", 1, 2], ["splice", 2, 7], ["copy", 7, 8],
            ["trigraph", 8, 11], ["copy", 11, 12], ["splice", 12, 14],
            ["copy", 14, 15], ["newline", 15, 16],
        ])
        self.assertEqual(record["phase2"]["sha256"], sha256("AB{λC\n".encode()).hexdigest())
        for physical, logical in [
            ("x\\\\\n\n", "x\\\n"), ("?\\\n?=\n", "??=\n"),
            ("x\\ \ny\n", "x\\ \ny\n"), ("???=\r", "?#\n"),
            ("x\ufeffy\r\n", "x\ufeffy\n"), ("", ""), ("\ufeff", ""),
        ]:
            with self.subTest(physical=physical):
                self.assertEqual(phase2_text(build(physical.encode())), logical)

    def test_final_line_diagnostics_preserve_input(self):
        for raw, reason, span in [(b"x", "missing final newline", [1, 1]),
                                  (b"x??/\r\n", "terminal backslash-newline", [1, 6])]:
            with self.subTest(raw=raw):
                record = build(raw)
                self.assertEqual(record["phase2"]["diagnostics"], [{"reason": reason, "span": span}])
                self.assertEqual(replay(record, original=raw), raw)
                with self.assertRaisesRegex(ValueError, reason):
                    phase2_text(record)
                with self.assertRaisesRegex(ValueError, reason):
                    construct(raw, source_id="fixture.c", bindings=True)
        self.assertEqual(build(b"")["phase2"]["diagnostics"], [])

    def test_recomputed_receipt_still_refuses_wrong_geometry_or_phase(self):
        raw = b"??=define X 1\n"
        record = build(raw)
        for mutation in ("glyphs", "phase2", "input_bytes", "occurrences"):
            with self.subTest(mutation=mutation):
                altered = deepcopy(record)
                if mutation == "glyphs":
                    altered["glyphs"]["88"]["turn"] = [1, 3]
                elif mutation == "phase2":
                    altered["phase2"]["segments"][0][0] = "copy"
                elif mutation == "input_bytes":
                    altered["input_bytes"] += 1
                else:
                    altered["occurrences"] = altered["occurrences"][1:]
                del altered["receipt"]
                wire = json.dumps(altered, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
                altered["receipt"] = sha256(wire.encode("ascii")).hexdigest()
                with self.assertRaises(ValueError):
                    replay(altered)
        with self.assertRaises(ValueError):
            replay(record, original=raw + b"\n")
        with self.assertRaises(ValueError):
            build(b"\xff")
        with self.assertRaises(ValueError):
            construct(raw, source_id="", bindings=False)
        with self.assertRaises(ValueError):
            construct(raw, source_id="fixture.c", bindings=1)

    @unittest.skipUnless(shutil.which("cc"), "C17 compiler required for preprocessor oracle")
    def test_preprocessor_witness(self):
        raw = b"??=def??/\r\nine ANSWER 3\\\n7U\nANSWER\n"
        record = build(raw)
        self.assertEqual(phase2_text(record), "#define ANSWER 37U\nANSWER\n")
        cc = subprocess.run(["cc", "-std=c17", "-pedantic-errors", "-E", "-P", "-x", "c", "-"],
                            input=replay(record), capture_output=True, check=True)
        self.assertEqual(cc.stdout.strip(), b"37U")

    def test_cli_verified_recovery_and_no_overwrite(self):
        with TemporaryDirectory() as tmp, redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            root = Path(tmp)
            source, record, output = (root / name for name in ("x.c", "x.json", "copy.c"))
            raw = b'/* raw */\r\n'
            source.write_bytes(raw)
            main(["build", str(source), str(record)])
            self.assertEqual(json.loads(record.read_bytes())["source_id"], "x.c")
            main(["verify", str(record), "--original", str(source)])
            main(["recover", str(record), str(output)])
            self.assertEqual(raw, output.read_bytes())
            output.write_bytes(b"previous")
            with self.assertRaises(SystemExit):
                main(["recover", str(record), str(output)])
            self.assertEqual(b"previous", output.read_bytes())
            old_record = record.read_bytes()
            with self.assertRaises(SystemExit):
                main(["build", str(source), str(record)])
            self.assertEqual(old_record, record.read_bytes())

    def test_cli_refuses_duplicate_json_members_at_any_depth(self):
        with TemporaryDirectory() as tmp, redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            root = Path(tmp)
            path, out = root / "x.json", root / "copy.c"
            wire = json.dumps(build(b"X\n"))
            for member in ('"profile":', '"utf32be":'):
                with self.subTest(member=member):
                    path.write_text(wire.replace(member, member + '"contradiction",' + member, 1))
                    for command in [["verify", str(path)], ["recover", str(path), str(out)]]:
                        with self.assertRaises(SystemExit):
                            main(command)
                    self.assertFalse(out.exists())


if __name__ == "__main__":
    unittest.main()
# ratios: loc_comments=133:9 imports_exports=13:2 calls_definitions=80:9
