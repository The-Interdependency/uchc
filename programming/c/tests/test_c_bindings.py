# ratios: loc_comments=110:7 imports_exports=9:3 calls_definitions=60:8
# === CHECKS ===
# id: c17_uint_function_check
#   proves: c17_uint_function_relation
#   call: self::CBindingTests.test_native_compiler_witness
#   requires: Python 3.12, pinned UCNS and UCHC, C17 compiler with 32-value-bit unsigned int
# === END CHECKS ===
"""Compare fixed C witness programs to independent native executions."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from c_gonol import construct, replay
from uchc_halving import replay_closed


def program(body, name="measure"):
    return f"unsigned int {name}(void) {{ {body} }}\n".encode("utf-8")


def build(source):
    return construct(source, source_id="fixture.c", bindings=True)


class CBindingTests(unittest.TestCase):
    def test_shadowing_reads_and_reaching_writes(self):
        raw = program("unsigned int x=3u; unsigned int y=0U; "
                      "{unsigned int x=5u; x=x+1u; y=x;} return x+y;")
        record = build(raw)
        result = record["uint_function"]
        outer, output, inner, new_x, new_y, returned = result["events"]
        self.assertEqual([row["value"] for row in result["events"]], [3, 0, 5, 6, 6, 9])
        self.assertNotEqual(outer["scope"], inner["scope"])
        for read, decl, latest in (
            (new_x["reads"][0], inner, inner), (new_y["reads"][0], inner, new_x),
            (returned["reads"][0], outer, outer), (returned["reads"][1], output, new_y)
        ):
            self.assertEqual((read["declaration"], read["write"]), (decl["target"], latest["target"]))
        self.assertEqual(new_y["declaration"], output["target"])
        self.assertEqual(result["return_value"], 9)
        restored = "".join(replay_closed(result["closed"]).recover())
        self.assertEqual(restored, "".join(raw.decode().split()))
        self.assertEqual(replay(record, original=raw), raw)

    def test_spliced_identifier_and_trigraph_brace_origins(self):
        raw = b"unsigned int f(void) ??< unsigned int ab??/\r\ncd=1u; return abcd; ??>\r\n"
        result = build(raw)["uint_function"]
        decl, returned = result["events"]
        spans = result["token_spans"]
        self.assertEqual([raw[slice(*span)] for span in spans[decl["scope"]]], [b"??<"])
        physical = [raw[slice(*span)] for span in spans[decl["target"]]]
        self.assertEqual(physical, [b"a", b"b", b"c", b"d"])
        self.assertGreater(spans[decl["target"]][2][0], spans[decl["target"]][1][1])
        self.assertEqual(returned["reads"][0]["declaration"], decl["target"])
        self.assertEqual(returned["value"], 1)

    def test_invalid_and_out_of_profile(self):
        for body in ("unsigned int x=x; return x;", "unsigned int x=1u; {unsigned int x=x;} return x;",
                     "unsigned int x=1u; unsigned int x=2u; return x;", "{unsigned int x=1u;} return x;",
                     "return x;", "return 1u; {}", "{return 1u;}", "{}", "unsigned int x; return 1u;",
                     "return 1;", "return 01u;", "return 0x1u;", "return 4294967296u;", "return -1u;",
                     "return 1u + +1u;", "return 1u++1u;", "return 1u+2uf;", "return 1u*2u;",
                     "unsigned int return=1u; return 1u;", "unsigned int _Reserved=1u; return 1u;"):
            with self.subTest(body=body), self.assertRaises(ValueError):
                build(program(body))
        for source in (program("return 0u;", "main"), program("return 1u;", "_Reserved"),
                       program("return 0u;") + program("return 0u;", "f"),
                       b"unsigned int f() { return 0u; }\n", b"int f(void) {return 1;}\n",
                       b"#define X 1u\nunsigned int f(void){return X;}\n"):
            with self.subTest(source=source), self.assertRaises(ValueError):
                build(source)

    def test_resealed_false_scope_origin_or_geometry_fails(self):
        original = build(program("unsigned int x=7u; x=x+3u; return x;"))
        for alter in (
            lambda r: r["events"][-1]["reads"][0].update(write=0),
            lambda r: r["events"][0].update(scope=-1),
            lambda r: r["token_spans"][0].pop(),
            lambda r: r["closed"]["vectors"].pop("additive_resultant"),
        ):
            changed = deepcopy(original)
            alter(changed["uint_function"])
            del changed["receipt"]
            wire = json.dumps(changed, ensure_ascii=True, allow_nan=False,
                              separators=(",", ":"), sort_keys=True).encode("ascii")
            changed["receipt"] = sha256(wire).hexdigest()
            with self.assertRaises(ValueError):
                replay(changed)

    def test_native_compiler_witness(self):
        cases = [
            ("packet_count", "return 4294967295U;", 4294967295),
            ("uchc_wrap", "return 4294967295u+1U;", 0),
            ("uchc_changed", "return 4294967295u+2U;", 1),
            ("uchc_scopes", "unsigned int x=5u; unsigned int y=0u; "
             "{unsigned int x=4294967295U; y=x+7u;} return x+y;", 11),
            ("uchc_join", "unsigned int a??/\r\nb=3u; // 😀 ??/\nreturn 99u;\nreturn ab+1u;", 4),
        ]
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            sources = []
            predictions = []
            for name, body, expected in cases:
                raw = program(body, name)
                record = build(raw)
                sources.append(replay(record, original=raw))
                predicted = record["uint_function"]["return_value"]
                self.assertEqual(predicted, expected)
                predictions.append(predicted)
            header = '#include <limits.h>\n#include <stdio.h>\n'
            header += '_Static_assert(UINT_MAX == 4294967295U, "32-bit unsigned int target required");\n'
            calls = "".join(f'printf("%u\\n", {name}());\n' for name, _, _ in cases)
            (root / "witness.c").write_bytes(header.encode() + b"".join(sources)
                                            + f"int main(void) {{\n{calls}return 0;\n}}\n".encode())
            subprocess.run(["cc", "-std=c17", "-pedantic-errors", "witness.c", "-o", "witness"],
                           cwd=root, check=True, capture_output=True)
            native = subprocess.run(["./witness"], cwd=root, check=True, text=True, capture_output=True)
            self.assertEqual([int(line) for line in native.stdout.splitlines()], predictions)
            duplicate = program("unsigned int x=1u; unsigned int x=2u; return x;")
            (root / "invalid.c").write_bytes(duplicate)
            compiler = subprocess.run(["cc", "-std=c17", "-pedantic-errors", "-c", "invalid.c"],
                                      cwd=root, capture_output=True)
            self.assertNotEqual(compiler.returncode, 0)
            with self.assertRaisesRegex(ValueError, "duplicate declaration"):
                build(duplicate)
# ratios: loc_comments=110:7 imports_exports=9:3 calls_definitions=60:8
