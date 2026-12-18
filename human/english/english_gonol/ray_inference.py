"""Opt-in OEWN 2025 ray experiment. Run python -m english_gonol.ray_inference english-wordnet-2025.xml.gz

Use https://en-word.net/static/english-wordnet-2025.xml.gz (Open English
WordNet, CC BY 4.0). Keep the existing paired and shifted definition pools.
Register the center, siblings and surviving left/right sequences at SPACE.
Score average forward incidence per candidate spoke across all context
depths. This is a polar ablation without heat, spin or native affine offsets.
Random layouts permute adjacent frequency ranks in blocks of ten, fixing
SPACE, all counts and the inventory. Ties share one unit of top credit.
"""
# === MODULE_BUILD ===
# id: english_ray_inference
# module_kind: experiment
# public_surface: experiment
# === END MODULE_BUILD ===
# === CONTRACTS ===
# id: masked_ray_ranking
# given: fixed OEWN definition pools and a 235-position layout
# then: rank using only reconstructed ray counts before checking labels
# === END CONTRACTS ===
import gzip
import json
import random
import sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from fractions import Fraction
from functools import cache
from importlib.resources import files

from ucns.normal_grid import sequence, star
from ucns.ray_incidence import rays, incidence
from .heat_inference import PAIRS
from .lexical_grid import TURNS, bearing
from .recursive_heat import runs


def definitions(path):
    names = set(' '.join(PAIRS).split())
    ids, glosses = defaultdict(list), {}
    with gzip.open(path) as stream:
        for _, node in ET.iterparse(stream):
            if node.tag == 'LexicalEntry':
                name = node.find('Lemma').get('writtenForm')
                if name in names:
                    ids[name].extend(s.get('synset') for s in node.findall('Sense'))
                node.clear()
            elif node.tag == 'Synset':
                glosses[node.get('id')] = [d.text for d in node.findall('Definition')]
                node.clear()
    return {w: [runs(d) for key in ids[w] for d in glosses[key]] for w in names}


def layout(seed):
    turns = TURNS.copy()
    if seed is not None:
        rows = json.loads(files('english_gonol.data').joinpath('frequency_even_235.json').read_bytes())['rows']
        ranked = [bytes.fromhex(k).decode() for k, a, b, _ in
                  sorted(rows, key=lambda row: (-(row[1]+row[2]), row[0])) if k != '20']
        rng = random.Random(seed)
        for start in range(0, len(ranked), 10):
            block = ranked[start:start+10]
            slots = [turns[c] for c in block]
            rng.shuffle(slots)
            turns.update(zip(block, slots))
    return turns


def experiment(data, seed):
    turns = layout(seed)

    @cache
    def word(text):
        return sequence(turns.get(c, bearing(c)) for c in text)

    @cache
    def section(parts):
        return Counter(t for _, t in rays(sequence(map(word, parts))))

    @cache
    def directions(text):
        return tuple(t for _, t in rays(word(text)))

    @cache
    def hits(t):
        step = Fraction(1, 235)
        return tuple(p for p in (t, (t-step) % 1, (t+step) % 1)
                     if any(incidence(t, [p], step)))

    extras = {t for defs in data.values() for parts in defs for x in parts
              for t in directions(x)} - set(turns.values())
    if extras:
        raise ValueError('non-inventory turns require a new cone policy')
    pairs = [p.split() for p in PAIRS]
    totals = [Counter(), Counter()]
    @cache
    def branch(d):
        return sequence(map(word, d))

    for n, (target, _) in enumerate(pairs):
        pools = [sorted({x for parts in data[pairs[(n+s) % len(pairs)][1]] for x in parts})
                 for s in (0, 1)]
        for j, parts in enumerate(data[target]):
            branches = [word(target)] + [branch(tuple(d)) for k, d in
                                         enumerate(data[target]) if k != j]
            fixed = Counter(t for _, t in rays(star(branches)))
            for i, answer in enumerate(parts):
                if not answer.isalpha():
                    continue
                marks = fixed.copy()
                for side in (parts[:i], parts[i+1:]):
                    if side:
                        marks.update(section(tuple(side)))
                weights = {}
                for t in set().union(*(directions(x) for pool in pools for x in pool)):
                    weights[t] = sum(marks[p] for p in hits(t))
                for pool, out in zip(pools, totals):
                    scores = {x: Fraction(sum(weights[t] for t in directions(x)),
                                          len(directions(x))) for x in pool}
                    best = max(scores.values())
                    ties = list(scores.values()).count(best)
                    out['blanks'] += 1
                    out['covered'] += answer in scores
                    out['unique'] += scores.get(answer) == best and ties == 1
                    out['credit'] += (scores.get(answer) == best) / ties
    return totals


if __name__ == '__main__':
    data = definitions(sys.argv[1])
    for seed in [None, *range(19)]:
        print(json.dumps([seed, experiment(data, seed)]), flush=True)
