# ratios: loc_comments=163:11 imports_exports=12:2 calls_definitions=99:11
# === CHECKS ===
# id: java_physical_source_check
#   proves: java_physical_unicode_replay
#   call: self::JavaSourceTests.test_native_glyphs_and_physical_replay
# id: java_translation_check
#   proves: java_unicode_escape_translation
#   call: self::JavaSourceTests.test_translation_matches_java_compiler_observations
# === END CHECKS ===
"""Behavioral qualification for Java SE 21 physical and translated source."""
from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
from fractions import Fraction
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from java_gonol import construct, replay, translated_text
from java_gonol.__main__ import main


def build(raw):
    return construct(raw, source_id="Probe.java")


class JavaSourceTests(unittest.TestCase):
    def test_native_glyphs_and_physical_replay(self):
        text = "\ufeff// e ë e\u0308 🐍 e\r\n\x1a"
        raw = text.encode()
        record = build(raw)
        self.assertEqual(record["source_sha256"], sha256(raw).hexdigest())
        self.assertEqual(record["occurrences"], list(map(ord, text)))
        self.assertEqual(len(record["glyphs"]), len(set(text)))
        for char in text:
            with self.subTest(char=char):
                row = record["glyphs"][str(ord(char))]
                angle = Fraction((ord(char) - 32) % 0x110000, 0x110000)
                self.assertEqual(row["utf32be"], char.encode("utf-32-be").hex())
                self.assertEqual(row["utf8"], char.encode().hex())
                self.assertEqual(row["turn"], [angle.numerator, angle.denominator])
        self.assertEqual(record["glyphs"]["32"]["public_position"], 0)
        self.assertIsNone(record["glyphs"][str(ord("🐍"))]["public_position"])
        self.assertEqual(replay(record, original=raw), raw)
        self.assertEqual(translated_text(record), text.replace("\r\n", "\n"))
        self.assertNotEqual(build("ë".encode())["receipt"], build("e\u0308".encode())["receipt"])
        self.assertNotEqual(record["receipt"], construct(raw, source_id="Elsewhere.java")["receipt"])

    def test_utf16_units_trace_to_physical_spelling(self):
        source = "ë𐀀" + r"\uD800\uDC00\u000d" + "\nλ\r\nx"
        record = build(source.encode())
        view = record["translation"]
        self.assertEqual(view["status"], "ok")
        self.assertEqual(view["units"], [
            [0xEB, 0, 1], [0xD800, 1, 2], [0xDC00, 1, 2],
            [0xD800, 2, 8], [0xDC00, 8, 14], [10, 14, 21], [0x3BB, 21, 22],
            [10, 22, 24], [120, 24, 25],
        ])
        byte_offsets = [0]
        for scalar in record["occurrences"]:
            width = len(bytes.fromhex(record["glyphs"][str(scalar)]["utf8"]))
            byte_offsets.append(byte_offsets[-1] + width)
        unit_spellings = [source.encode()[byte_offsets[start]:byte_offsets[end]].decode()
                          for _, start, end in view["units"]]
        self.assertEqual(unit_spellings, ["ë", "𐀀", "𐀀", r"\uD800", r"\uDC00", "\\u000d\n", "λ", "\r\n", "x"])
        self.assertEqual(translated_text(record), "ë𐀀𐀀\nλ\nx")

    def test_backslash_eligibility_and_line_terminators(self):
        cases = [
            ("", ""), ("A", "A"), ("\r\n\n\r", "\n\n\n"), ("\x85\u2028", "\x85\u2028"),
            (r"\uuuu0041", "A"), (r"\\u005a", r"\\u005a"), (r"\\\u005a", "\\\\Z"),
            (r"\u005cu005a", r"\u005a"), (r"\u005c\u005a", "\\Z"),
            (r"\u005c\\u0041", "\\\\A"), (r"\u000d\u000a", "\n"),
            ("\r" + r"\u000a", "\n"), (r"\u000d" + "\n", "\n"),
            (r"\uD800", "\ud800"), (r"\uDC00", "\udc00"),
            (r"\uDC00\uD800", "\udc00\ud800"), (r"\uD83D\uDE00", "😀"),
            (r"\uD800\\u0061", "\ud800" + r"\\u0061"),
            (r"\U0001F600", r"\U0001F600"), (r"\\u12", r"\\u12"),
        ]
        for source, expected in cases:
            with self.subTest(source=source):
                record = build(source.encode())
                self.assertEqual(translated_text(record), expected)
                self.assertEqual(replay(record), source.encode())

    def test_bad_escape_is_addressable_and_preserves_raw_bytes(self):
        for source, span in [(r"\u", [0, 2]), (r"ö\uu0z", [1, 6]), (r"\uＦ000", [0, 3]),
                             (r"// \u00g0", [3, 8])]:
            with self.subTest(source=source):
                raw = source.encode()
                record = build(raw)
                self.assertEqual(record["translation"]["status"], "error")
                self.assertEqual(record["translation"]["span"], span)
                self.assertEqual(replay(record, original=raw), raw)
                with self.assertRaises(ValueError):
                    translated_text(record)
                with self.assertRaises(ValueError):
                    construct(raw, source_id="Probe.java", bindings=True)

    def test_ill_formed_physical_utf8_is_refused(self):
        for data in (b"\xc0\x80", b"\xed\xa0\x80", b"\xf4\x90\x80\x80", b"x\xe2\x82"):
            with self.subTest(data=data), self.assertRaises(UnicodeDecodeError):
                build(data)

    def test_replay_rederives_native_geometry_and_translated_provenance(self):
        original = b"x\\u0078\r\n"
        record = build(original)
        for alter in (lambda r: r["glyphs"]["120"].update(turn=[0, 1]),
                      lambda r: r["translation"]["units"][1].__setitem__(1, 0),
                      lambda r: r["translation"]["units"][0].__setitem__(1, False),
                      lambda r: r["occurrences"].pop(),
                      lambda r: r.update(source_sha256="0" * 64)):
            with self.subTest(alter=alter):
                altered = deepcopy(record)
                alter(altered)
                del altered["receipt"]
                wire = json.dumps(altered, ensure_ascii=True, sort_keys=True, separators=(",", ":")).encode("ascii")
                altered["receipt"] = sha256(wire).hexdigest()
                with self.assertRaises(ValueError):
                    replay(altered, original=original)
        with self.assertRaises(ValueError):
            replay(record, original=b"xx\n")

    def test_cli_build_verify_recover_and_preserve_existing_output(self):
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            folder = Path(tmp)
            source, artifact, recovered = (folder / name for name in ("Probe.java", "record.json", "copy.java"))
            raw = b"// \\u0061\r\nclass Probe {}\n"
            source.write_bytes(raw)
            main(["build", str(source), str(artifact)])
            self.assertEqual(json.loads(artifact.read_text())["source_id"], source.name)
            main(["verify", str(artifact), "--original", str(source)])
            main(["recover", str(artifact), str(recovered)])
            self.assertEqual(recovered.read_bytes(), raw)
            recovered.write_bytes(b"already present")
            with self.assertRaises(SystemExit):
                main(["recover", str(artifact), str(recovered)])
            self.assertEqual(recovered.read_bytes(), b"already present")

    def test_cli_rejects_duplicate_members_before_verification_or_recovery(self):
        raw = b"x"
        wire = json.dumps(build(raw))
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(StringIO()):
            root = Path(tmp)
            source, artifact, recovered = (root / f for f in ("Probe.java", "ambiguous.json", "out.java"))
            source.write_bytes(raw)
            for key in ("source_sha256", "utf32be"):
                member = json.dumps(key) + ":"
                self.assertEqual(wire.count(member), 1)
                artifact.write_text(wire.replace(member, member + '"contradiction",' + member))
                for args in (["verify", artifact, "--original", source], ["recover", artifact, recovered]):
                    with self.subTest(key=key, command=args[0]), redirect_stderr(StringIO()) as errors:
                        with self.assertRaises(SystemExit) as failure:
                            main(list(map(str, args)))
                        self.assertNotEqual(failure.exception.code, 0)
                        self.assertIn("duplicate JSON member", errors.getvalue())
                        self.assertFalse(recovered.exists())

    def test_translation_matches_java_compiler_observations(self):
        # Only these two authored fixtures go to javac. Refeeding the translated
        # text would incorrectly perform Unicode-escape translation twice.
        raw = br'''class Probe {
    public static void main(String[] args) {
        String s = "\\u005a|\uD83D\uDE00|\uD800|\u005c\u005c";
        // escaped line break \uu000a for (char ch : s.toCharArray()) System.out.println((int)ch);
    }
}'''
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "Probe.java"
            javac = ["java", "-m", "jdk.compiler/com.sun.tools.javac.Main", "-source", "21", "-target", "21",
                     "-encoding", "UTF-8", "-d", tmp, str(source)]
            record = build(raw)
            self.assertIn("// escaped line break \n for", translated_text(record))
            source.write_bytes(replay(record, original=raw))
            subprocess.run(javac, check=True, capture_output=True)
            output = subprocess.check_output(["java", "-cp", tmp, "Probe"], text=True)
            self.assertEqual(list(map(int, output.splitlines())),
                             [92, 117, 48, 48, 53, 97, 124, 0xD83D, 0xDE00, 124, 0xD800, 124, 92])
            invalid = raw.replace(br"\uu000a", br"\uu0X0a")
            bad_record = build(invalid)
            with self.assertRaises(ValueError):
                translated_text(bad_record)
            source.write_bytes(replay(bad_record, original=invalid))
            rejected = subprocess.run(javac, capture_output=True)
            self.assertNotEqual(rejected.returncode, 0)
# ratios: loc_comments=163:11 imports_exports=12:2 calls_definitions=99:11
