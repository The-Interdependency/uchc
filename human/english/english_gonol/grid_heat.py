"""Measure surface glyph use on a completed English grid without changing it."""
# === MODULE_BUILD ===
# id: english_grid_heat
# module_name: grid_heat
# module_kind: measurement
# public_surface: count, render
# === END MODULE_BUILD ===
# === CONTRACTS ===
# id: english_surface_heat
# given: EWT and written GUM text payloads
# then: observations share exact bearings, denominators and a common intensity scale
# === END CONTRACTS ===
import csv
import json
import sqlite3
from collections import Counter
from importlib.resources import files
from pathlib import Path

from .lexical_grid import CLOCKWISE, bearing, restore, surfaces


def count(folder, written):
    counts = Counter()
    records = 0
    for split in ('train', 'dev', 'test'):
        name = 'gum' if written else 'ewt'
        path = Path(folder) / f'en_{name}-ud-{split}.conllu'
        with path.open(encoding='utf-8') as stream:
            include = not written
            for line in stream:
                if written and line.startswith('# newdoc'):
                    include = False
                if written and line.startswith('# meta::modality = '):
                    include = line.rstrip() == '# meta::modality = written'
                if include and line.startswith('# text = '):
                    counts.update(line[9:].removesuffix('\n'))
                    records += 1
    return counts, records


def render(database, ewt, gum, output):
    import matplotlib.pyplot as plt
    import numpy as np
    from matplotlib.colors import LogNorm
    db = sqlite3.connect(Path(database).resolve().as_uri() + '?mode=ro', uri=True)
    try:
        for table in ('definitions', 'stars', 'affixes', 'centered'):
            if not db.execute(f'SELECT 1 FROM {table} LIMIT 1').fetchone():
                raise ValueError('incomplete lexical construction')
        slots = db.execute('SELECT slot,root FROM inventory ORDER BY slot').fetchall()
        recovered = tuple(surfaces(restore(db, key)) for _, key in slots)
        if recovered != CLOCKWISE or [i for i, _ in slots] != list(range(len(CLOCKWISE))):
            raise ValueError('glyph recovery failed')
    finally:
        db.close()
    inventory = json.loads(files('english_gonol.data').joinpath('frequency_even_235.json').read_text())
    sets = [count(ewt, False), count(gum, True)]
    for i, (c, records) in enumerate(sets):
        reference = inventory['sources'][i]
        if records != reference['records'] or c.total() != reference['characters']:
            raise ValueError('source coverage differs')
        if any(c[bytes.fromhex(row[0]).decode()] != row[i+1] for row in inventory['rows']):
            raise ValueError('corpus differs from the pinned inventory')
    path = Path(output)
    path.mkdir(parents=True, exist_ok=True)
    a, b = [c for c, _ in sets]
    with (path / 'glyphs.csv').open('w', newline='', encoding='utf-8') as stream:
        writer = csv.writer(stream)
        writer.writerow(['slot', 'scalar', 'character_name', 'ewt', 'gum_written', 'combined'])
        import unicodedata
        for i, c in enumerate(recovered):
            writer.writerow([i, f'U+{ord(c):04X}', unicodedata.name(c, 'UNNAMED'), a[c], b[c], a[c]+b[c]])
    angle = np.array([float(bearing(c))*2*np.pi for c in recovered])
    for name, title, counter in [('EWT', 'English Web Treebank', a),
                                 ('GUM', 'Written GUM', b), ('Combined', 'Combined', a+b)]:
        fig = plt.figure(figsize=(8, 9), facecolor='#071823')
        ax = fig.add_axes([.06, .19, .88, .75], projection='polar', facecolor='#071823')
        ax.set_theta_zero_location('N')
        ax.set_theta_direction(-1)
        ax.set_axis_off()
        norm = LogNorm(1e-6, .2, clip=True)
        cm = plt.get_cmap('inferno')
        rates = np.array([counter[c]/counter.total() for c in recovered])
        colors = [cm(norm(v)) if v else '#374856' for v in rates]
        ax.bar(angle, .52, bottom=.42, width=.94*2*np.pi/235, color=colors)
        ax.set_ylim(0, 1.09)
        for c, t in zip(recovered, angle):
            if c in 'abcdefghijklmnopqrstuvwxyz ':
                ax.text(t, 1.075 if c == ' ' else 1.01, c if c != ' ' else 'SPACE', color='white', fontsize=10,
                        ha='center', va='center')
        ax.text(0, 0, f'{counter.total():,}\nglyphs', ha='center', va='center',
                fontsize=18, color='white')
        fig.text(.5,.954,title,ha='center',color='white',fontsize=22)
        bar = fig.colorbar(plt.cm.ScalarMappable(norm=norm, cmap=cm),
                           cax=fig.add_axes([.14,.14,.72,.021]), orientation='horizontal')
        bar.set_ticks([1e-6,1e-5,.0001,.001,.01,.1],labels=['1','10','100','1k','10k','100k'])
        bar.ax.tick_params(colors='white')
        fig.text(.5,.065,'Occurrences per million  ·  log scale  ·  gray means absent',
                 ha='center',color='white')
        fig.text(.5,.031,'235 clockwise positions  /  EWT and written GUM  /  labels limited to a–z and SPACE',
                 ha='center',color='#bed2d6',fontsize=9)
        fig.savefig(path / (name+'.png'), dpi=160)
        plt.close(fig)


if __name__ == '__main__':
    import sys
    render(*sys.argv[1:])
