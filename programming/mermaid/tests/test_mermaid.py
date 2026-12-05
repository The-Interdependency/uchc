import copy
import unittest
from mermaid_gonol import construct, replay, projection, relations, wire

class MermaidTest(unittest.TestCase):
    def build(self, text):
        return construct(text.encode(), source_id="fixture")
    def test_source(self):
        text = 'flowchart TD\r\nA["Café"] -->|requires| B\r\n'
        r=self.build(text)
        self.assertEqual(replay(r), text.encode())
        self.assertIn(str(ord("é")), r["glyphs"])
        self.assertEqual(r["relations"]["edges"][0]["label"], "requires")
    def test_direction_and_multiplicity(self):
        p=projection(self.build("graph LR\nA --> B\nA --> B"))
        self.assertEqual(p["edges"], [["A","B","-->",None,None,2]])
        self.assertNotEqual(p, projection(self.build("graph LR\nB --> A\nA --> B")))
        self.assertNotEqual(p, projection(self.build("graph LR\nA <--> B")))
    def test_layout_equivalence(self):
        self.assertEqual(projection(self.build("graph LR\nA --> B")),
                         projection(self.build("flowchart TD\n  A-->B\n%% note\n")))
    def test_reciprocal(self):
        self.assertEqual(projection(self.build("graph LR\nA <--> B")),
                         projection(self.build('graph TD\nB <--> A["A"]')))
    def test_nested(self):
        p=projection(self.build("graph LR\nsubgraph G\nsubgraph H\nA --> B\nend\nend"))
        self.assertEqual(p["groups"], {"G":None,"H":"G"})
        self.assertEqual(p["nodes"]["A"], ["A","H"])
    def test_refuse(self):
        for text in ["graph LR\nA --- B","graph LR\nA --> B --> C","graph LR\nend",
                     "graph LR\nsubgraph G\nA","graph LR\nclick A x",
                     'graph LR\nA["x"]\nA["y"]']:
            with self.subTest(text=text), self.assertRaises(ValueError):
                relations(text)
    def test_tamper(self):
        r=self.build("graph LR\nA --> B")
        changed=copy.deepcopy(r)
        changed["relations"]["edges"][0]["source"]="B"
        with self.assertRaises(ValueError): replay(changed)
if __name__=="__main__": unittest.main()
