"""OEWN lexical constructions in exact recursive grids. Candidate, opt-in."""
# === MODULE_BUILD ===
# id: english_lexical_grid
# module_name: lexical_grid
# module_kind: construction
# public_surface: spelling, sequential, dependent, completions, build, restore
# === END MODULE_BUILD ===
# === CONTRACTS ===
# id: english_grid_storage
# given: declared text, definition memberships and affix descriptions
# then: geometry recovers spelling without consulting lexical indexes
# === END CONTRACTS ===
import json
import re
import sqlite3
from fractions import Fraction
from functools import lru_cache
from pathlib import Path

from ucns import normal_grid as grid
from ucns.scalar_bearing import unicode_scalar_turn, scalar_from_turn
from .unicode_construction import CLOCKWISE
from .language.affixes import load_affix_inventory
from .language.source import load_oewn_2025

TURNS = {c: Fraction(i, len(CLOCKWISE)) for i, c in enumerate(CLOCKWISE)}
LETTERS = {t: c for c, t in TURNS.items()}


def bearing(c):
    return TURNS[c] if c in TURNS else unicode_scalar_turn(c)


def letter(t):
    if t in LETTERS:
        return LETTERS[t]
    c = scalar_from_turn(t)
    if bearing(c) != t:
        raise ValueError("noncanonical English turn")
    return c


@lru_cache(maxsize=32768)
def spelling(text):
    return grid.sequence(map(bearing, text))


def sequential(*units):
    """Declared segmentation only, e.g. sequential('h', 'a', 'l', 'ving')."""
    return grid.sequence(spelling(s) if len(s) > 1 else bearing(s) for s in units)


def dependent(*units):
    return grid.star(spelling(s) if len(s) > 1 else bearing(s) for s in units)


def surfaces(frame):
    def flatten(part):
        if isinstance(part, Fraction):
            return letter(part)
        return ''.join(map(flatten, part))
    kind, parts = grid.read(frame)
    return tuple(map(flatten, parts)) if kind == 'star' else flatten(parts)


def completions(masked, slot, candidates):
    """Fill one empty interior with whole grids satisfying the native joint.

    Input is a local sequence whose boundary spokes, including normal
    coordinates, remain observed. No text, word IDs or scores enter fitting.
    """
    if not 0 <= slot < len(masked) or masked[slot].interior:
        raise ValueError("expected an open slot")
    for child in candidates:
        if not child:
            raise ValueError("empty candidate")
        placed = masked[slot]._replace(interior=child)
        trial = masked[:slot] + (placed,) + masked[slot+1:]
        try:
            kind, _ = grid.read(trial)
        except ValueError:
            continue
        if kind != 'sequence':
            raise ValueError("expected a sequential joint")
        yield trial


def _legacy(rows):
    """Rebuild legacy frames from complete interiors, checking the older observations."""
    roots = [item for item in rows if not item[1]]
    origin = roots[0][0] if roots else Fraction()
    if len(roots) > 1 or not rows:
        raise ValueError("invalid legacy frame")
    simultaneous = all(r in (0, 1) for _, r, _ in rows)
    parts = []
    previous = origin
    for turn, radius, child in sorted(rows, key=lambda item: item[1]):
        if radius:
            parts.append(child or (turn - previous) % 1)
            if not simultaneous:
                previous = turn
    result = grid.star(parts) if simultaneous else grid.sequence(parts)
    if roots:
        result = grid.centered(roots[0][2], result)
    if sorted((s.turn, s.radius, s.interior) for s in result) != sorted(rows):
        raise ValueError("legacy geometry is inconsistent")
    return result


def _components(entries):
    if type(entries) is not list:
        raise ValueError("expected a coordinate array")
    for item in entries:
        if (type(item) is not list or len(item) < 3
                or any(type(i) is not int for i in item) or item[-1] <= 0):
            raise ValueError("invalid vector component")
        yield tuple(item[:-2]), Fraction(item[-2], item[-1])


def _reader(db):
    """Resolve shared subframes. References address storage only."""
    version = db.execute('PRAGMA user_version').fetchone()[0]
    if version not in (0, 2, 3):
        raise ValueError("unknown grid format")

    @lru_cache(8192)
    def load(key):
        row = db.execute('SELECT spokes FROM frames WHERE id=?', (key,)).fetchone()
        if not row:
            raise ValueError("missing interior")
        result = []
        for entry in json.loads(row[0]):
            if type(entry) is not list or len(entry) != {0: 4, 2: 6, 3: 5}[version]:
                raise ValueError("wrong grid coordinate count")
            a, b, d, child, *extra = entry
            if (any(type(n) is not int for n in (a, b, d)) or b <= 0 or d < 0
                    or (version == 2 and (any(type(x) is not int for x in extra)
                                          or extra[1] <= 0))):
                raise ValueError("invalid rational coordinate")
            if child is not None and (type(child) is not int or not 0 < child < key):
                raise ValueError("invalid child reference")
            triple = Fraction(a, b), Fraction(1, d) if d else Fraction(), load(child) if child else ()
            if version == 3:
                result.append((*triple, tuple(_components(extra[0]))))
            elif version == 2:
                result.append((*triple, Fraction(*extra)))
            else:
                result.append(triple)
        if version != 3:
            frame = _legacy([row[:3] for row in result])
            if version == 2 and sorted(result) != sorted(
                    (s.turn, s.radius, s.interior, s.rise2) for s in frame):
                raise ValueError("inconsistent legacy normal height")
            return frame
        # A sequence accumulates exact vector blocks in radial order.
        # No coefficient is reconstructed from the child being checked.
        offset = ()
        frame = []
        for turn, radius, interior, block in sorted(result, key=lambda r: r[1]):
            offset = offset + block if 0 < radius < 1 else block
            frame.append(grid.Spoke(turn, radius, interior, offset))
        return tuple(frame)
    return load


def restore(db, root):
    frame = _reader(db)(root)
    if any(not s.radius for s in frame):
        grid.separate(frame)
    else:
        grid.read(frame)
    return frame


def _lexicon(source, output, targets=None):
    """Create one new SQLite database. Never replace an existing construction."""
    snapshot = load_oewn_2025(source)
    synsets = snapshot.synset_map()
    entries = snapshot.lexemes
    required = None
    if targets is not None:
        targets = set(targets)
        entries = tuple(entry for entry in entries if entry.lemma in targets)
        if {entry.lemma for entry in entries} != targets:
            raise ValueError("requested lexical owner missing")
        required = {sense.synset_id for entry in entries for sense in entry.senses}
    with Path(output).open('xb'):
        pass
    db = sqlite3.connect(output)
    try:
        db.executescript("""
        BEGIN;
        PRAGMA user_version=3;
        CREATE TABLE frames(id INTEGER PRIMARY KEY, spokes TEXT NOT NULL);
        CREATE TABLE words(surface TEXT PRIMARY KEY, root INTEGER NOT NULL);
        CREATE TABLE definitions(synset TEXT, position INTEGER, root INTEGER);
        CREATE TABLE senses(lemma INTEGER, pos TEXT, sense TEXT, synset TEXT);
        CREATE TABLE stars(owner INTEGER PRIMARY KEY, root INTEGER NOT NULL);
        CREATE TABLE forms(lemma INTEGER, form INTEGER, pos TEXT);
        CREATE TABLE affixes(name TEXT, spelling INTEGER, conditions INTEGER);
        """)
        def save(frame, children=()):
            return db.execute('INSERT INTO frames(spokes) VALUES(?)',
                              (_pack(frame, dict(children)),)).lastrowid

        ids = {}
        def word(text):
            if text not in ids:
                frame = spelling(text)
                if surfaces(frame) != text:
                    raise ValueError("spelling recovery differs")
                ids[text] = save(frame)
                db.execute('INSERT INTO words VALUES(?,?)', (text, ids[text]))
            return ids[text]

        @lru_cache(4096)
        def sentence(text):
            runs = re.findall(r'\s+|\w+|[^\w\s]+', text)
            frames = [spelling(s) for s in runs]
            return grid.sequence(frames), [(f, word(s)) for s, f in zip(runs, frames)]

        definitions = {}
        for syn in snapshot.synsets:
            if required is not None and syn.synset_id not in required:
                continue
            for i, text in enumerate(syn.definitions):
                frame, refs = sentence(text)
                root = save(frame, refs)
                definitions[syn.synset_id, i] = root
                db.execute('INSERT INTO definitions VALUES(?,?,?)', (syn.synset_id, i, root))
        print('Definitions', len(definitions), flush=True)
        owners = {}
        for entry in entries:
            key = word(entry.lemma)
            for form in entry.forms:
                db.execute('INSERT INTO forms VALUES(?,?,?)', (key, word(form), entry.part_of_speech))
            for sense in entry.senses:
                syn = synsets[sense.synset_id]
                db.execute('INSERT INTO senses VALUES(?,?,?,?)',
                           (key, entry.part_of_speech, sense.sense_id, sense.synset_id))
                for i, text in enumerate(syn.definitions):
                    owners.setdefault(key, []).append((text, definitions[syn.synset_id, i]))
        for owner, members in owners.items():
            # Read stored interiors without source labels. Distinct definitions
            # can have identical surfaces, so preserve every incidence.
            frames = [restore(db, key) for _, key in members]
            root = save(grid.star(frames), [(f, key) for f, (_, key) in zip(frames, members)])
            db.execute('INSERT INTO stars VALUES(?,?)', (owner, root))
        for affix in load_affix_inventory():
            descriptions = [s for s in (affix.kind, affix.primary, *affix.families, affix.notes) if s]
            children = [sentence(s) for s in descriptions]
            refs = [(f, save(f, links)) for f, links in children]
            db.execute('INSERT INTO affixes VALUES(?,?,?)', (affix.affix_id, word(affix.bare),
                       save(grid.star(f for f, _ in children), refs)))
        db.commit()
    finally:
        db.close()


def _blocks(frame):
    previous = ()
    for s in sorted(frame, key=lambda x: x.radius):
        if 0 < s.radius < 1:
            if s.vector[:len(previous)] != previous:
                raise ValueError("disconnected vector prefix")
            block = s.vector[len(previous):]
            previous = s.vector
        else:
            block = s.vector
        yield s, [[*path, v.numerator, v.denominator] for path, v in block]


def _pack(frame, refs):
    return json.dumps([[s.turn.numerator, s.turn.denominator,
                        s.radius.denominator if s.radius else 0,
                        refs[s.interior] if s.interior else None, block]
                       for s, block in _blocks(frame)], separators=(',', ':'))


def _center_batch(args):
    uri, rows = args
    db = sqlite3.connect(uri, uri=True)
    try:
        load = _reader(db)
        out = []
        for key, star in rows:
            center = load(key)
            local = load(star)
            raw = json.loads(db.execute('SELECT spokes FROM frames WHERE id=?', (star,)).fetchone()[0])
            refs = {s.interior: row[3] for s, row in zip(local, raw)}
            refs[center] = key
            out.append((star, _pack(grid.centered(center, local), refs)))
        return out
    finally:
        db.close()


def _extras(db, store):
    from .language.character_definitions import load_character_definition_table
    db.execute('CREATE TABLE characters(scalar TEXT PRIMARY KEY, root INTEGER)')
    for c, item in load_character_definition_table().items():
        if item.hmmm:
            continue
        values = [v for v in (*item.classes, item.pronunciation, *item.orthographic,
                               item.number_name, *item.numerology) if v]
        if values:
            center = spelling(c)
            children = tuple(map(spelling, values))
            refs = {f: store(_pack(f, {})) for f in (center, *children)}
            root = store(_pack(grid.centered(center, grid.star(children)), refs))
            db.execute('INSERT INTO characters VALUES(?,?)', (c, root))
    # Declared example. Do not segment unrelated words by matching a suffix.
    db.execute('CREATE TABLE examples(root INTEGER, conditions INTEGER)')
    ving = spelling('ving')
    word_frame = sequential('h', 'a', 'l', 'ving')
    refs = {ving: store(_pack(ving, {}))}
    example = store(_pack(word_frame, refs))
    refs[word_frame] = example
    context = store(_pack(grid.centered(ving, grid.star([word_frame])), refs))
    db.execute('INSERT INTO examples VALUES(?,?)', (example, context))


def complete(output, workers=1):
    """Embed the center of every lexical and affix star, then admit all 235 glyphs."""
    from concurrent.futures import ProcessPoolExecutor
    uri = Path(output).resolve().as_uri()
    db = sqlite3.connect(uri + '?mode=rw', uri=True)
    try:
        if db.execute('PRAGMA user_version').fetchone()[0] != 3:
            raise ValueError('completion requires a v3 build')
        rows = db.execute('SELECT owner,root FROM stars UNION ALL SELECT spelling,conditions FROM affixes').fetchall()
        if not rows:
            raise ValueError("no stars")
        batches = [(uri + '?mode=ro', rows[i:i+512]) for i in range(0, len(rows), 512)]
        with ProcessPoolExecutor(max_workers=workers) as pool:
            updates = [pair for batch in pool.map(_center_batch, batches) for pair in batch]
        db.execute('BEGIN')
        db.execute('CREATE TABLE centered(local INTEGER PRIMARY KEY, root INTEGER UNIQUE)')
        def store(data):
            return db.execute('INSERT INTO frames(spokes) VALUES(?)', (data,)).lastrowid
        _extras(db, store)
        for local, data in updates:
            db.execute('INSERT INTO centered VALUES(?,?)', (local, store(data)))
        db.execute('CREATE TABLE inventory(slot INTEGER PRIMARY KEY, root INTEGER UNIQUE)')
        for i, c in enumerate(CLOCKWISE):
            db.execute('INSERT INTO inventory VALUES(?,?)', (i, store(_pack(spelling(c), {}))))
        db.commit()
    finally:
        db.close()


def build(source, output, workers=1, targets=None):
    """Build all lexical owners, or an explicit source-resolved inference scope."""
    _lexicon(source, output, targets)
    complete(output, workers)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source')
    parser.add_argument('output')
    parser.add_argument('--workers', type=int, default=1)
    parser.add_argument('--targets', nargs='+', help='optional exact lexical owner scope')
    build(**vars(parser.parse_args()))
