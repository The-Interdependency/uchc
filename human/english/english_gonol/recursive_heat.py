"""Observe the v3 English grid without changing its geometry or assigning senses."""
# === MODULE_BUILD ===
# id: english_recursive_heat
# module_kind: measurement
# public_surface: records, build
# === END MODULE_BUILD ===
# === CONTRACTS ===
# id: english_heat_coverage
# given: v3 English frames, EWT and written GUM
# then: count exact surfaces, center exposure and inherited incidence independently
# === END CONTRACTS ===
import csv
import json
import re
import sqlite3
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction
from importlib.resources import files
from pathlib import Path

from .lexical_grid import spelling, grid, surfaces, letter, _reader
from .language.affixes import load_affix_inventory


def runs(text):
    return re.findall(r'\s+|\w+|[^\w\s]+', text)


def records(folder, written):
    for split in ('train', 'dev', 'test'):
        name = 'gum' if written else 'ewt'
        path = Path(folder) / f'en_{name}-ud-{split}.conllu'
        include = not written
        with path.open(encoding='utf-8') as stream:
            for line in stream:
                if written and line.startswith('# newdoc'):
                    include = False
                if written and line.startswith('# meta::modality = '):
                    include = line.rstrip() == '# meta::modality = written'
                if include and line.startswith('# text = '):
                    yield line[9:].removesuffix('\n')


def _record(text):
    units = runs(text)
    frame = grid.sequence(map(spelling, units))
    if surfaces(frame) != text:
        raise ValueError("record differs after grid construction")
    return len(frame)


def _batch(job):
    uri, start = job
    db = sqlite3.connect(uri, uri=True)
    load = _reader(db)
    try:
        for key, raw in db.execute('SELECT id,spokes FROM frames WHERE id>=? AND id<? ORDER BY id',
                                   (start, start+512)):
            frame = load(key)
            raw = json.loads(raw)
            children = tuple(r[3] for r in raw if r[3] is not None)
            if any(not s.radius for s in frame):
                center, spokes = grid.separate(frame)
                kind, label, arity = 'centered', surfaces(center), len(spokes)
                _, parts = grid.read(spokes)
            elif all(s.radius == 1 for s in frame):
                _, parts = grid.read(frame)
                kind, label, arity = 'star', '', len(frame)
            else:
                _, parts = grid.read(frame)
                kind = 'sequence' if children else 'spelling'
                label, arity = surfaces(frame), len(frame)
            # Closed interiors travel through their stored references. Inline
            # primitive occurrences have no reference, but still inherit heat.
            # Read their local turns from the native inverse, retaining repeats.
            primitives = tuple((p.numerator, p.denominator) for p in parts
                               if isinstance(p, Fraction))
            yield key, kind, label, arity, children, primitives
    finally:
        db.close()


def _read_batch(job):
    return list(_batch(job))


def project(database, output, workers):
    """Read every native frame, including frames with no observations."""
    uri = Path(database).resolve().as_uri()+'?mode=ro'
    db = sqlite3.connect(uri, uri=True)
    try:
        if db.execute('PRAGMA user_version').fetchone()[0] != 3:
            raise ValueError('version 3 required')
        count, first, last = db.execute('SELECT count(*),min(id),max(id) FROM frames').fetchone()
        if first != 1 or last != count:
            raise ValueError('expected the contiguous released grid')
        with Path(output).open('x', encoding='utf8') as out, ProcessPoolExecutor(workers) as pool:
            jobs = ((uri, i) for i in range(1, last+1, 512))
            for n, batch in enumerate(pool.map(_read_batch, jobs)):
                for row in batch:
                    out.write(json.dumps(row, ensure_ascii=False)+'\n')
                if n % 100 == 0:
                    print('frames', batch[-1][0], flush=True)
    finally:
        db.close()


def corpus(ewt, gum, output, workers):
    inventory = json.loads(files('english_gonol.data').joinpath('frequency_even_235.json').read_text())
    with Path(output).open('x', encoding='utf8', newline='') as stream, ProcessPoolExecutor(workers) as pool:
        writer = csv.writer(stream)
        writer.writerow(['arity', 'ewt', 'gum', 'surface'])
        counts = [Counter(records(ewt, False)), Counter(records(gum, True))]
        for i, freq in enumerate(counts):
            expected = inventory['sources'][i]
            chars = Counter()
            for text, n in freq.items():
                for c in text:
                    chars[c] += n
            if (freq.total() != expected['records'] or chars.total() != expected['characters']
                    or any(chars[bytes.fromhex(row[0]).decode()] != row[i+1] for row in inventory['rows'])):
                raise ValueError('corpus differs from pinned inventory')
        texts = sorted(counts[0].keys() | counts[1].keys())
        for text, arity in zip(texts, pool.map(_record, texts, chunksize=16)):
            writer.writerow([arity, counts[0][text], counts[1][text], text])


def _span_counts(texts, patterns, affixes):
    # Search exact run boundaries, including case, interior spaces and punctuation.
    root = {}
    for surface in patterns:
        node = root
        for unit in runs(surface):
            node = node.setdefault(unit, {})
        node[None] = surface
    spans, edges, glyphs, units = Counter(), Counter(), Counter(), Counter()
    checks = [(x.affix_id, re.compile(
        (r'(?<!\w)' + re.escape(x.bare) + r'(?=\w)') if x.kind == 'prefix' else
        (r'(?<=\w)' + re.escape(x.bare) + r'(?!\w)'))) for x in affixes]
    for text, n in texts.items():
        pieces = runs(text)
        for c in text:
            glyphs[c] += n
        for name, pattern in checks:
            edges[name] += n * sum(1 for _ in pattern.finditer(text))
        for i, part in enumerate(pieces):
            units[part] += n
            node = root
            for j in range(i, len(pieces)):
                node = node.get(pieces[j])
                if node is None:
                    break
                if None in node:
                    spans[node[None]] += n
    return spans, edges, glyphs, units


def _roles(db):
    roles = {}
    for table, column, tag in [('words','root','spelling'), ('definitions','root','definition'),
                               ('inventory','root','glyph'), ('characters','root','character star'),
                               ('stars','root','definition star'), ('affixes','conditions','affix star'),
                               ('examples','root','declared sequence'), ('examples','conditions','example star')]:
        for key, in db.execute(f'SELECT {column} FROM {table}'):
            roles[key] = tag
    for local, key in db.execute('SELECT local,root FROM centered'):
        roles[key] = 'centered '+roles[local]
    return roles


def _observe(frames, primitives, db, roles, texts):
    counts = _span_counts(texts, {row[1] for row in frames.values() if row[0] != 'star'},
                          load_affix_inventory())
    spans, edges, glyphs, units = counts
    direct, trigger, inherited = Counter(), Counter(), Counter()
    primitive_heat = Counter()
    aliases = dict(db.execute('SELECT local,root FROM centered'))
    affixes = {key: name for key, name in db.execute('SELECT conditions,name FROM affixes')}
    for key, (kind, label, _, _) in frames.items():
        if kind in ('sequence', 'spelling'):
            direct[key] = glyphs[label] if roles.get(key) == 'glyph' else spans[label]
        elif kind == 'centered':
            trigger[key] = glyphs[label] if roles.get(key) == 'character star' else spans[label]
    for local, center in aliases.items():
        if local in affixes:
            trigger[center] = edges[affixes[local]]
        trigger[local] = trigger[center]
    # Multiple identical siblings each receive the parent's multiplicity.
    # Local and centered charts describe the same incidence. Expand only once.
    for key in reversed(frames):
        if key in aliases:
            continue
        heat = direct[key] + trigger[key] + inherited[key]
        if heat:
            for child in frames[key][3]:
                inherited[child] += heat
            # An inventory glyph is already the primitive observation, not a
            # parent occurrence of itself. A one-letter word still has its own
            # spelling role and contributes its real constituent incidence.
            if roles.get(key) != 'glyph':
                for turn in primitives[key]:
                    primitive_heat[turn] += heat
    # Inventory frames can follow their parents in storage. Assign primitive
    # totals only after traversing all frame references, avoiding order loss.
    for key, role in roles.items():
        if role == 'glyph':
            turns = primitives[key]
            if len(turns) != 1 or letter(turns[0]) != frames[key][1]:
                raise ValueError('invalid native glyph inventory')
            inherited[key] = primitive_heat[turns[0]]
    primitive_direct = {turn: glyphs[letter(turn)]
                        for turns in primitives.values() for turn in turns}
    return direct, trigger, inherited, units, (primitive_direct, primitive_heat)


def _write(path, headings, rows):
    with path.open('w', newline='', encoding='utf8') as out:
        writer = csv.writer(out)
        writer.writerow(headings)
        writer.writerows(rows)


def aggregate(database, projection, corpus_file, output):
    path = Path(output)
    path.mkdir(exist_ok=True, parents=True)
    frames, primitives = {}, {}
    with Path(projection).open(encoding='utf8') as stream:
        for row in map(json.loads, stream):
            if len(row) != 6:
                raise ValueError('primitive-aware heat projection required; rebuild projection')
            k, kind, label, arity, children, turns = row
            if k in frames:
                raise ValueError('duplicate projected frame')
            frames[k] = kind, label, arity, children
            primitives[k] = tuple(Fraction(*turn) for turn in turns)
            for turn in primitives[k]:
                letter(turn)  # Require an admitted exact scalar bearing.
    with Path(corpus_file).open(encoding='utf8', newline='') as stream:
        rows = list(csv.DictReader(stream))
    db = sqlite3.connect(Path(database).resolve().as_uri()+'?mode=ro',uri=True)
    try:
        if list(frames) != [k for k, in db.execute('SELECT id FROM frames ORDER BY id')]:
            raise ValueError('frame coverage differs')
        if any(child >= key for key, row in frames.items() for child in row[3]):
            raise ValueError("child must precede parent")
        roles = _roles(db)
        aliases = dict(db.execute('SELECT local,root FROM centered'))
        for local, center in aliases.items():
            _, _, arity, children = frames[local]
            frames[local] = 'star', frames[center][1], arity, children
        heat = [_observe(frames, primitives, db, roles,
                         {row['surface']:int(row[c]) for row in rows if int(row[c])})
                for c in ('ewt','gum')]
        _write(path/'affixes.csv', ['affix','surface','frame','ewt_boundary','gum_boundary'],
               ((name,frames[word][1],key,heat[0][1][key],heat[1][1][key])
                for name,word,key in db.execute('SELECT name,spelling,conditions FROM affixes')))
    finally:
        db.close()
    cols = [f'{corpus}_{mode}' for corpus in ('ewt','gum') for mode in ('direct','center','inherited')]
    turns = sorted({turn for items in primitives.values() for turn in items})
    _write(path/'glyphs.csv', ['turn_numerator','turn_denominator','scalar',*cols],
           ((turn.numerator, turn.denominator, letter(turn),
             *(value for group in heat
               for value in (group[4][0][turn], 0, group[4][1][turn])))
            for turn in turns))
    summary = defaultdict(Counter)
    def table():
        for k, (kind,label,arity,children) in frames.items():
            role = roles.get(k, kind)
            values = [counts[k] for group in heat for counts in group[:3]]
            row = summary[role, arity]
            row['frames'] += 1
            row['active'] += int(any(values))
            row.update(dict(zip(cols,values)))
            yield [k, role, arity, label, *values, ' '.join(map(str,children))]
    _write(path/'frames.csv', ['id','role','arity','surface',*cols,'children'],table())
    _write(path/'arity.csv',['role','arity','frames','active',*cols],
           ((role,n,x['frames'],x['active'],*(x[c] for c in cols))
            for (role,n),x in sorted(summary.items())))
    _write(path/'runs.csv',['unit','ewt','gum'],
           ((t,heat[0][3][t],heat[1][3][t]) for t in sorted(heat[0][3].keys()|heat[1][3].keys())))
    _write(path/'records.csv',['arity','ewt','gum','surface'],
           ((r['arity'],r['ewt'],r['gum'],r['surface']) for r in rows))


def build(database, ewt, gum, output, workers=1):
    from tempfile import TemporaryDirectory
    with TemporaryDirectory() as tmp:
        projection = Path(tmp)/'frames.jsonl'
        observed = Path(tmp)/'records.csv'
        project(database, projection, workers)
        corpus(ewt, gum, observed, workers)
        aggregate(database, projection, observed, output)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ('database','ewt','gum','output'):
        parser.add_argument(arg)
    parser.add_argument('--workers', type=int, default=1)
    build(**vars(parser.parse_args()))
