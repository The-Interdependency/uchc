# ratios: loc_comments=96:7 imports_exports=7:3 calls_definitions=51:8
# === CHECKS ===
# id: java21_local_int_method_check
#   proves: java21_local_int_method
#   call: self::BindingTests.test_fixed_java_compiler_and_jvm_witnesses
#   requires: Python 3.12, pinned native inputs and JDK 21 or later
# === END CHECKS ===
"""Only the fixed witness programs below are passed to javac or the JVM."""
from copy import deepcopy
from pathlib import Path
import subprocess
import tempfile
import unittest

from java_gonol.source import construct, replay
from uchc_halving import replay_closed


def program(body, cls="Sample", method="value"):
    return f"class {cls} {{ public static int {method}() {{ {body} }} }}".encode()


def build(source):
    return construct(source, source_id="Sample.java", bindings=True)


class BindingTests(unittest.TestCase):
    def test_reaching_writes_and_disjoint_scopes(self):
        source = program("int a=1; {int b=2; a=a+b;} {int b=4; a=a+b;} return a;")
        result = build(source)
        method = result["int_method"]
        first, left, write1, right, write2, ret = method["events"]
        self.assertEqual([event["value"] for event in method["events"]], [1, 2, 3, 4, 7, 7])
        self.assertNotEqual(left["scope"], right["scope"])
        for read, declaration, last_write in [
            (write1["reads"][0], first, first), (write1["reads"][1], left, left),
            (write2["reads"][0], first, write1), (write2["reads"][1], right, right),
            (ret["reads"][0], first, write2),
        ]:
            self.assertEqual((read["declaration"], read["write"]),
                             (declaration["target"], last_write["target"]))
        root = replay_closed(method["closed"])
        self.assertEqual("".join(root.recover()), source.decode().replace(" ", ""))
        self.assertEqual(method["return_value"], 7)
        self.assertEqual(replay(result, original=source), source)

    def test_escaped_tokens_retain_physical_spans(self):
        source = program(r"int \u0078=3; return x \u002b 1;")
        method = build(source)["int_method"]
        decl, ret = method["events"]
        (span,) = method["token_spans"][decl["target"]]
        self.assertEqual(source[slice(*span)], br"\u0078")
        (read,) = ret["reads"]
        self.assertEqual(source[slice(*method["token_spans"][read["token"]][0])], b"x")
        self.assertEqual(read["declaration"], decl["target"])
        self.assertEqual(method["return_value"], 4)

    def test_corrupt_semantic_edges_and_geometry_fail_replay(self):
        record = build(program("int a=2; a=a+1; return a;"))
        for mutate in (
            lambda m: m["events"][-1]["reads"][0].update(write=0),
            lambda m: m["events"][1].update(frame="stale"),
            lambda m: m["token_spans"][0][0].__setitem__(0, 1),
            lambda m: m["closed"]["vectors"].pop("additive_resultant"),
        ):
            changed = deepcopy(record)
            mutate(changed["int_method"])
            with self.assertRaises(ValueError):
                replay(changed)

    def test_invalid_and_out_of_profile(self):
        for body in ("int x=x; return x;", "int x=1; {int x=2;} return x;",
                     "{int x=1;} return x;", "int x; return 0;", "return 1; int x=3;",
                     "{return 2;}", "int a=4;", "return 00;", "return 2147483648;",
                     "return 0xA;", "return 1++2;", "return 3-2;", "return 1*2;",
                     "int true=1; return true;", "int _=1; return 0;", "return 0;\v"):
            with self.subTest(body=body), self.assertRaises(ValueError):
                build(program(body))
        for source in (program("return 1;", method="getClass"), b"class A{}",
                       b"class A {static int f(int x){return x;}}", program("return 1;") + b"class B{}"):
            with self.subTest(source=source), self.assertRaises(ValueError):
                build(source)

    def test_fixed_java_compiler_and_jvm_witnesses(self):
        cases = [
            ("Wrap", "int i=2147483647; i=i+1; return i;", -2147483648),
            ("Twice", "return 2147483647+2147483647+3;", 1),
            ("Scopes", "int x=10; {int y=2; x=x+y;} {int y=4; x=x+y;} return x;", 16),
            ("Escapes", r"int \u0078=3; // 😀 \u000a return x\u002b1;", 4),
        ]
        compiler = ["java", "--module", "jdk.compiler/com.sun.tools.javac.Main", "-source", "21", "-target", "21",
                    "-encoding", "UTF-8", "-proc:none"]
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            predictions = []
            for cls, body, expected in cases:
                source = program(body, cls)
                (root / f"{cls}.java").write_bytes(source)
                predicted = build(source)["int_method"]["return_value"]
                self.assertEqual(predicted, expected)
                predictions.append(str(predicted))
            calls = "\n".join(f"System.out.println({cls}.value());" for cls, _, _ in cases)
            (root / "Harness.java").write_text(
                f"class Harness {{ public static void main(String[] args) {{ {calls} }} }}", encoding="utf-8")
            subprocess.run([*compiler, "Harness.java", *(f"{cls}.java" for cls, _, _ in cases)],
                           cwd=root, check=True, capture_output=True)
            actual = subprocess.run(["java", "-cp", str(root), "Harness"], check=True,
                                    cwd=root, text=True, capture_output=True)
            self.assertEqual(actual.stdout.splitlines(), predictions)
            bad = program("int x=1; {int x=2;} return x;")
            (root / "Sample.java").write_bytes(bad)
            refused = subprocess.run([*compiler, "Sample.java"], cwd=root, capture_output=True)
            self.assertNotEqual(refused.returncode, 0)
            with self.assertRaisesRegex(ValueError, "overlapping local declaration"):
                build(bad)
# ratios: loc_comments=96:7 imports_exports=7:3 calls_definitions=51:8
