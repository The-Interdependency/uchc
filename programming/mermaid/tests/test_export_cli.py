"""Check the user-facing exporter using producer records and written diagrams."""
from contextlib import redirect_stderr
import io
import json
from pathlib import Path
import tempfile
import unittest

from english_gonol.sentence_relations import construct
from mermaid_gonol import relations
from mermaid_gonol.__main__ import main
from mermaid_gonol.exporter import export_mermaid


class ExportCommandTests(unittest.TestCase):
    def test_gate_diagram_and_failed_retry(self):
        with tempfile.TemporaryDirectory() as folder:
            source, output = (Path(folder) / name for name in ("gate.json", "gate.mmd"))
            record = construct("The gate between the fields is open.")
            source.write_text(json.dumps(record))
            main(["export", str(source), str(output), "--view", "relations"])
            saved = output.read_bytes()
            diagram = relations(saved.decode())
            edges = {(diagram["nodes"][e["source"]]["label"], e["label"],
                      diagram["nodes"][e["target"]]["label"]) for e in diagram["edges"]}
            self.assertEqual(edges, {("gate", "state", "open"), ("gate", "between", "the fields"),
                                     ("gate", "separates", "Unresolved"), ("gate", "own boundary", "Unresolved")})
            for bad in [json.dumps({**record, "source":"Other."}), '{"profile":"a","profile":"b"}']:
                source.write_text(bad)
                with self.assertRaises(SystemExit), redirect_stderr(io.StringIO()):
                    main(["export", str(source), str(output), "--view", "relations"])
                self.assertEqual(output.read_bytes(), saved)

    def test_boundary_spaces_survive_mermaid_layout(self):
        from mermaid_gonol.drawing import label_text
        self.assertEqual(label_text("  two words  "), "~0020~~0020~two words~0020~~0020~")
        self.assertEqual(label_text("a  b"), "a~0020~~0020~b")
        self.assertNotEqual(label_text(" "), label_text("~0020~"))

    def test_boundaries(self):
        record = construct("The gate is open.")
        for item, view in [({}, "occurrence"), (record, "execution-order")]:
            with self.assertRaises(ValueError):
                export_mermaid(item, view)
        self.assertEqual(export_mermaid(record, "occurrence-order"), export_mermaid(record, "occurrence"))
