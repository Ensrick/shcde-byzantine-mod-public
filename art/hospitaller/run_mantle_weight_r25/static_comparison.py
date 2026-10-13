"""Recompute exact self intersections and compare the saved paired diagnostics."""
import json
import sys
from pathlib import Path

import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'combat_ready_slash_r17'))
from common_r17 import dump, fit, sha

root = Path(sys.argv[sys.argv.index('--root') + 1])
rows = {}
for name in ('static_contacts', 'static_no_contacts'):
    report = json.loads((root / name / 'diagnostic.json').read_text())
    raw = np.load(root / name / 'samples.npz')
    triangles = [tuple(int(i) for i in face) for face in raw['triangles']]
    exact = []
    for phase, coords in enumerate(raw['mantle'], 1):
        points = [Vector(tuple(point)) for point in coords]
        pairs = [(a, b) for a, b in fit.crossings(points, triangles, points, triangles)
                 if a < b and not set(triangles[a]).intersection(triangles[b])]
        exact.append(dict(frame=phase, actual_disjoint_self_crossings=len(pairs)))
    rows[name] = dict(report_sha256=sha(root / name / 'diagnostic.json'),
        raw_sha256=sha(root / name / 'samples.npz'), exact_intersections=exact,
        first_step=report['rows'][1], final=report['rows'][-1],
        historical_metric_note='Contacts-on report field self_crossings is broad-phase candidates only; corrected exact counts live here.' if name == 'static_contacts' else None)
dump(root / 'static_comparison.json', dict(branches=rows,
    observation='Object/equipment contact handling reproduces abrupt extreme edge strain at first static step. Contacts-off does not reproduce extreme strain through31 frames.',
    limits='Not a complete motion, wind response, drape approval or no-contact solution. Collider identity and contact-recipe cause remain to isolate.'))
print('R25 STATIC PAIRED', json.dumps({name:dict(first_step=entry['first_step'], final=entry['final'], exact_end=entry['exact_intersections'][-1]) for name,entry in rows.items()}), flush=True)
