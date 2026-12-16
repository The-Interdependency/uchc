# Exact definition stars

This research candidate couples supplied definitions to a head at distance R/2. Orthogonal spokes are an experimental choice. The inverse recovers the head, an unordered family with multiplicity, and R. It cannot select a meaning. Ambiguous single spokes are refused.

From the repository root with the construction extra installed, run Python and enter

```python
from fractions import Fraction
from research.definition_star import word, definition_star, read_definition_star, observe

g = definition_star(word("word"), word("one"), word("two"), radius=Fraction(11, 7))
head, definitions, radius = read_definition_star(g)
print(observe(head), [observe(d) for d in definitions], radius)
```

Compare observations after reordering marks. Raw matrices depend on row order. The active English implementation and package exports are unchanged.
