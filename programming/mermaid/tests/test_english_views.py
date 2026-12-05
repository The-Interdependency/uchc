"""Independent semantic assertions on the exported diagram's parsed edges."""
from pathlib import Path
import tempfile
import unittest

from english_gonol.punctuation import parse_punctuation
from english_gonol.sentence_relations import construct
from mermaid_gonol import relations
from mermaid_gonol.english_views import english_view


def inspect(record, view):
    parsed = relations(english_view(record, view))
    nodes = {key: node["label"] for key, node in parsed["nodes"].items()}
    edges = [(e["source"], e["label"], e["target"]) for e in parsed["edges"]]
    return nodes, edges


class EnglishViewTests(unittest.TestCase):
    def test_distinct_occurrences_and_source_order(self):
        record = parse_punctuation("Jo Jo.")
        nodes, edges = inspect(record, "occurrence")
        self.assertEqual(nodes, {"s0_2": "Jo", "s2_3": "U+0020",
                                 "s3_5": "Jo", "s5_6": "."})
        self.assertEqual(edges, [("s0_2", "next", "s2_3"),
                                 ("s2_3", "next", "s3_5"), ("s3_5", "next", "s5_6")])
        self.assertEqual(inspect(construct("Jo Jo."), "occurrence"), (nodes, edges))
        self.assertEqual(inspect(parse_punctuation(""), "occurrence")[0], {"empty": "Empty source"})

    def test_vocative_changes_directional_role(self):
        for text, role in [("Let's eat, Grandma!", "addressee"), ("Let's eat Grandma!", "object")]:
            with self.subTest(text=text):
                nodes, edges = inspect(parse_punctuation(text), "relations")
                predicate_targets = [(rel, nodes[dst]) for src, rel, dst in edges if nodes[src] == "eat"]
                self.assertEqual(predicate_targets, [(role, "Grandma")])

    def test_nested_delimiters_and_unmatched_opener(self):
        nodes, edges = inspect(parse_punctuation("He ([go]) left!"), "containment")
        named = [(nodes[a], r, nodes[b]) for a, r, b in edges]
        self.assertIn(("parentheses.aside", "contains", "brackets.insertion"), named)
        nodes, edges = inspect(parse_punctuation("He (left"), "relations")
        self.assertIn(("delimiter.unresolved", "reason", "unmatched-opener"),
                      [(nodes[a], r, nodes[b]) for a, r, b in edges])

    def test_sentence_relation_uncertainty_survives(self):
        text = "The gate between the fields is open"
        nodes, edges = inspect(construct(text + "."), "relations")
        named = [(nodes[a], r, nodes[b]) for a, r, b in edges]
        self.assertIn(("gate", "state", "open"), named)
        self.assertIn(("gate", "between", "the fields"), named)
        self.assertIn(("gate", "own boundary", "Unresolved"), named)
        for predicate in ("is", "is marked by"):
            record = construct(text + ", and its boundary " + predicate + " the red frame.")
            nodes, edges = inspect(record, "relations")
            named = [(nodes[a], r, nodes[b]) for a, r, b in edges]
            self.assertIn(("own boundary", "is" if predicate == "is" else "marked-by",
                           "the red frame"), named)

    def test_replay_precedes_every_supported_view(self):
        punct = parse_punctuation("Let's eat, Grandma!")
        punct["events"][1]["role"] = "object"
        sentence = construct("The gate is open.")
        sentence["state"]["text"] = "closed"
        for record, views in [(punct, ("occurrence", "relations", "containment")),
                              (sentence, ("occurrence", "relations"))]:
            for view in views:
                with self.subTest(view=view), self.assertRaises(ValueError):
                    english_view(record, view)
        field_bound = construct("The gate is open.")
        field_bound["structural_input"] = {"boundary_decisions": []}
        with self.assertRaisesRegex(ValueError, "structural input required"):
            english_view(field_bound, "occurrence")

    def test_field_bound_replay_uses_its_producer(self):
        from english_gonol.language.source import LexemeRecord, SenseRecord, SynsetRecord, WordnetSnapshot
        from english_gonol.structural_construct import build
        from english_gonol.structural_query import StructuralField

        snapshot = WordnetSnapshot(
            lexemes=(LexemeRecord("entry", "n", (), (SenseRecord("s1", "n1", ()),)),),
            synsets=(SynsetRecord("n1", "n", ("entry",), ("The gate is open.",), ()),),
            source_tree_sha256="0" * 64, source_file_count=1)
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory) / "field"
            build(snapshot, out_dir=folder, public_position=lambda scalar: None,
                  producer={"standing": "fixture-only"})
            with StructuralField(folder) as field:
                record = construct("The gate is open.", field=field)
            self.assertIn("state", english_view(record, "relations", field=folder))
            record["structural_input"]["receipt_sha256"] = "0" * 64
            with self.assertRaisesRegex(ValueError, "replay mismatch"):
                english_view(record, "relations", field=folder)
