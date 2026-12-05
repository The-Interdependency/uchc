"""Regression witnesses for the inverse Mermaid flowchart projections."""
import copy
import unittest

from mermaid_gonol import construct, relations, wire
from mermaid_gonol.flowchart_views import flowchart_view
from hashlib import sha256

SOURCE = ('flowchart TD\r\nsubgraph Outer\r\nsubgraph Inner\r\n'
          'A["Été"] <--> B\r\nend\r\nend\r\nA -->|uses| B\r\nA -->|uses| B\r\n')


class FlowchartViewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = construct(SOURCE.encode(), source_id="nested.mmd")

    def test_repeated_mentions_follow_scalar_offsets_across_crlf(self):
        graph = relations(flowchart_view(self.record, "occurrence"))
        # Compute the expected mentions directly from the input, without the reader.
        starts = [SOURCE.index('A["'), SOURCE.index(" B") + 1,
                  SOURCE.index("A -->"), SOURCE.index("| B") + 2,
                  SOURCE.rindex("A -->"), SOURCE.rindex("| B") + 2]
        expected = [f"M{start}" for start in starts]
        self.assertEqual(set(graph["nodes"]), set(expected))
        self.assertEqual([(e["source"], e["target"]) for e in graph["edges"]],
                         list(zip(expected, expected[1:])))
        self.assertEqual({e["label"] for e in graph["edges"]}, {"next mention"})

    def test_each_edge_occurrence_direction_and_label_survive(self):
        graph = relations(flowchart_view(self.record, "relations"))
        self.assertEqual([(e["source"], e["target"], e["direction"], e["label"])
                          for e in graph["edges"]],
                         [("N_A", "N_B", "<-->", None),
                          ("N_A", "N_B", "-->", "uses"), ("N_A", "N_B", "-->", "uses")])

    def test_node_scope_and_edge_scope_are_independent(self):
        graph = relations(flowchart_view(self.record, "containment"))
        expected = {("diagram", "G_Outer"), ("G_Outer", "G_Inner"),
                    ("G_Inner", "N_A"), ("G_Inner", "N_B"),
                    ("G_Inner", f"E{SOURCE.index('A[')}"),
                    ("diagram", f"E{SOURCE.index('A -->')}"),
                    ("diagram", f"E{SOURCE.rindex('A -->')}")}
        self.assertEqual({(e["source"], e["target"]) for e in graph["edges"]}, expected)

    def test_resealed_stale_relations_refused_by_every_view(self):
        record = copy.deepcopy(self.record)
        record["relations"]["edges"][0]["scope"] = None
        del record["receipt"]
        record["receipt"] = sha256(wire(record)).hexdigest()
        for view in ("occurrence", "relations", "containment"):
            with self.subTest(view=view), self.assertRaises(ValueError):
                flowchart_view(record, view)

    def test_executable_looking_label_stays_data(self):
        source = 'graph LR\nA["%%{init: X}%% <script> click B"] --> B'
        record = construct(source.encode(), source_id="adversarial.mmd")
        diagram = flowchart_view(record, "relations")
        self.assertNotIn("<script>", diagram)
        graph = relations(diagram)
        self.assertEqual(set(graph["nodes"]), {"N_A", "N_B"})
        self.assertEqual(len(graph["edges"]), 1)
