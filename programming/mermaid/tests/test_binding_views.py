"""Fixed Rust u32 witnesses for the four Mermaid views."""
import copy
import unittest

from rust_gonol import construct
from mermaid_gonol import relations
from mermaid_gonol.binding_views import VIEWS, binding_view


def edges(graph):
    return [(row["source"], row["target"], row["label"]) for row in graph["edges"]]


class BindingViewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = ("fn f() -> u32 { let mut x: u32 = 1; { let x: u32 = x; } "
                      "x=x.wrapping_add(2); x }").encode()
        cls.record = construct(cls.source, source_id="fixed.rs", bindings=True)

    def exported(self, view):
        return relations(binding_view(self.record, view))

    def test_dependencies_distinguish_shadow_and_reaching_write(self):
        graph = self.exported("dependencies")
        arcs = edges(graph)
        # The inner initializer reads outer x, and the tail reads its reassignment.
        self.assertIn(("t9", "t21", "declaration"), arcs)
        self.assertIn(("t9", "t33", "declaration"), arcs)
        self.assertIn(("t24", "t33", "reaching write"), arcs)
        self.assertNotIn(("t17", "t33", "reaching write"), arcs)
        self.assertIn(("t33", "e3", "input"), arcs)

    def test_execution_order_and_return(self):
        graph = self.exported("execution-order")
        self.assertEqual(edges(graph), [
            ("e0", "e1", "next evaluated event"),
            ("e1", "e2", "next evaluated event"),
            ("e2", "e3", "next evaluated event"),
        ])
        self.assertIn("u32 3", graph["nodes"]["e3"]["label"])

    def test_containment_and_order(self):
        self.assertEqual(edges(self.exported("containment")), [
            ("function0", "b6", "contains"), ("b6", "b15", "contains"),
            ("b6", "e0", "contains"), ("b15", "e1", "contains"),
            ("b6", "e2", "contains"), ("b6", "e3", "contains"),
        ])
        graph = self.exported("occurrence")
        self.assertEqual(len(graph["nodes"]), 35)
        self.assertEqual(edges(graph), [(f"t{i}", f"t{i + 1}", "next token")
                                        for i in range(34)])

    def test_every_view_replays_and_refuses_missing_binding(self):
        bad = copy.deepcopy(self.record)
        bad["u32_function"]["events"][-1]["reads"][0]["write"] = 9
        physical = construct(self.source, source_id="fixed.rs")
        for view in VIEWS:
            with self.subTest(view=view):
                with self.assertRaisesRegex(ValueError, "replay"):
                    binding_view(bad, view)
                with self.assertRaisesRegex(ValueError, "binding record"):
                    binding_view(physical, view)
