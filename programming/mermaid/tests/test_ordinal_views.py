"""Check the projection against ordered slots from real UCHC constructors."""
from copy import deepcopy
from contextlib import redirect_stdout
import io
import json
import os
import unittest

from mermaid_gonol import relations
from mermaid_gonol.ordinal_views import ordinal_view
from uchc_halving import construct_sequence, construct_text, closed_record


def build_record():
    opts = {"ucns_source_root": os.environ.get("UCHC_HALVING_UCNS_ROOT")}
    word = construct_text("ëe", **opts)
    return closed_record(construct_sequence((word, word), **opts), **opts)


def edges(reading):
    return [(edge["source"], edge["label"], edge["target"]) for edge in reading["edges"]]


class OrdinalViewsTest(unittest.TestCase):
    def test_expanded_occurrence_repeats_shared_interior(self):
        record = build_record()
        diagram = ordinal_view(record, "occurrence")
        reading = relations(diagram)
        self.assertEqual(ordinal_view(record, "occurrence"), diagram)
        self.assertEqual(edges(reading), [
            ("o_0_0", "next glyph", "o_0_1"),
            ("o_0_1", "next glyph", "o_1_0"),
            ("o_1_0", "next glyph", "o_1_1"),
        ])
        self.assertEqual(reading["nodes"]["o_0_0"]["label"], reading["nodes"]["o_1_0"]["label"])
        self.assertNotEqual(reading["nodes"]["o_0_0"]["label"], reading["nodes"]["o_0_1"]["label"])

    def test_containment_reuses_child_and_preserves_both_slots(self):
        result = relations(ordinal_view(build_record(), "containment"))
        self.assertCountEqual(edges(result), [
            ("f0", "contains", "f0_p0"), ("f0", "contains", "f0_p1"),
            ("f1", "contains", "f1_p0"), ("f1", "contains", "f1_p1"),
            ("f1_p0", "interior", "f0"), ("f1_p1", "interior", "f0"),
        ])

    def test_affixiation_preserves_construction_order_at_each_scale(self):
        result = relations(ordinal_view(build_record(), "affixiation"))
        self.assertCountEqual(edges(result), [
            ("f0_p0", "next ordinal", "f0_p1"), ("f0_p1", "closes frame", "f0"),
            ("f0", "participates", "f1_p0"), ("f0", "participates", "f1_p1"),
            ("f1_p0", "next ordinal", "f1_p1"), ("f1_p1", "closes frame", "f1"),
        ])

    def test_all_views_refuse_changed_interiors(self):
        record = deepcopy(build_record())
        record["graph"]["nodes"][0]["construction"]["participants"].reverse()
        for view in ("occurrence", "affixiation", "containment"):
            with self.subTest(view=view), self.assertRaises(ValueError):
                ordinal_view(record, view)

    def test_cli_envelope_replays_both_extra_fields(self):
        from uchc_halving.cli import main
        out = io.StringIO()
        with redirect_stdout(out):
            args = ["--sequence", "ëe", "ëe"]
            if root := os.environ.get("UCHC_HALVING_UCNS_ROOT"):
                args.extend(["--ucns-source-root", root])
            main(args)
        envelope = json.loads(out.getvalue())
        self.assertEqual(ordinal_view(envelope, "occurrence"),
                         ordinal_view(envelope["closed"], "occurrence"))
        for field, value in [("recovered", "eëëe"), ("radii", [[True, 4], [1, 2]]),
                             ("surplus", 3)]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                ordinal_view(dict(envelope, **{field: value}), "containment")

    def test_oversize_expansion_preserves_compact_containment(self):
        opts = {"ucns_source_root": os.environ.get("UCHC_HALVING_UCNS_ROOT")}
        child = construct_text("a", **opts)
        for _ in range(13):
            child = construct_sequence((child, child), bearing="exit-heading-v1", **opts)
        record = closed_record(child, **opts)
        with self.assertRaisesRegex(ValueError, "8,?192"):
            ordinal_view(record, "occurrence")
        self.assertEqual(len(relations(ordinal_view(record, "containment"))["nodes"]), 41)


class LargeOccurrenceConfirmationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        opts = {"ucns_source_root": os.environ.get("UCHC_HALVING_UCNS_ROOT")}
        leaf = construct_text("a", **opts)
        child = leaf
        for _ in range(12):
            child = construct_sequence((child, child), bearing="exit-heading-v1", **opts)
        cls.at_threshold = closed_record(child, **opts)
        cls.above_threshold = closed_record(
            construct_sequence((child, leaf), bearing="exit-heading-v1", **opts), **opts)

    def assert_complete_chain(self, diagram, count):
        """All slots are distinct and all adjacent positions are connected."""
        reading = relations(diagram)
        self.assertEqual(len(reading["nodes"]), count)
        chain = reading["edges"]
        self.assertEqual(len(chain), count - 1)
        path = [chain[0]["source"]] + [edge["target"] for edge in chain]
        self.assertEqual(len(set(path)), count)
        self.assertEqual(path[:-1], [edge["source"] for edge in chain])

    def test_boundary_and_exact_confirmation_count(self):
        from mermaid_gonol.exporter import export_mermaid

        self.assert_complete_chain(
            export_mermaid(self.at_threshold, "occurrence", confirm_large=self.fail), 4096)
        requests = []

        def approve(count):
            requests.append(count)
            return True

        self.assert_complete_chain(
            export_mermaid(self.above_threshold, "occurrence-order", confirm_large=approve), 4097)
        self.assertEqual(requests, [4097])

    def test_terminal_confirmation_and_noninteractive_override(self):
        from contextlib import redirect_stderr
        from pathlib import Path
        import tempfile
        from unittest.mock import patch
        from mermaid_gonol.__main__ import main

        class Terminal(io.StringIO):
            def isatty(self):
                return True

        with tempfile.TemporaryDirectory() as folder:
            source, dest = Path(folder) / "record.json", Path(folder) / "diagram.mmd"
            source.write_text(json.dumps(self.above_threshold), encoding="utf-8")
            args = ["export", str(source), str(dest), "--view", "occurrence"]
            for answer, interactive, flags, approved in [
                ("y\n", True, [], True),
                ("n\n", True, [], False),
                ("\n", True, [], False),
                ("", True, [], False),
                ("yes\n", False, [], False),
                ("", False, ["--yes"], True),
            ]:
                with self.subTest(answer=answer, interactive=interactive, flags=flags):
                    dest.write_bytes(b"previous diagram")
                    stdin = Terminal(answer) if interactive else io.StringIO(answer)
                    err, out = Terminal(), Terminal()
                    with patch("sys.stdin", stdin), redirect_stderr(err), redirect_stdout(out):
                        try:
                            main(args + flags)
                        except SystemExit as exc:
                            if approved:
                                self.assertEqual(exc.code, 0)
                    message = (out.getvalue() + err.getvalue()).replace(",", "")
                    if interactive:
                        self.assertIn("4097", message)
                        self.assertIn("?", message)
                    elif not flags:
                        self.assertIn("--yes", message)
                        self.assertEqual(stdin.tell(), 0)
                    if approved:
                        self.assert_complete_chain(dest.read_text(encoding="utf-8"), 4097)
                    else:
                        self.assertEqual(dest.read_bytes(), b"previous diagram")
