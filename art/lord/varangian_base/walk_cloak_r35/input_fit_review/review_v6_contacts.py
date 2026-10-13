"""Independent actual V6 input contact localization; no Blender or model edits."""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

REPO = Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
ROOT = Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r35')
OUT = ROOT / 'input_fit_review/v6_contacts_v1'
OUT.mkdir(parents=True, exist_ok=False)
sys.path.insert(0, str(REPO / 'art/lord/varangian_base/elbow_fit_r32/audit_join'))
from triangle_contact import crossings

sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
capture = ROOT / 'input_fit_review/diagnostic_v1/source_surfaces.npz'
s = np.load(capture)
fitpath = ROOT / 'native_v6/INPUT_FIT.npz'
fit = np.load(fitpath)
original, current, triangles, pins = fit['before'], fit['after'], fit['triangles'], fit['pins']
assert np.array_equal(original, s['positions']) and np.array_equal(triangles, s['triangles'])
assert np.array_equal(current[pins], original[pins]) and np.array_equal(current[:, (0, 2)], original[:, (0, 2)])
inv = json.loads((ROOT / 'source/inventory.json').read_text())
exclude = {'Ground', 'CC0_Eyes', 'CC0_Eyebrows', 'Lord_Helmet_Lips_Jan_27', 'Lord_Mace'}
names = [o['name'] for o in inv['objects'] if o['type'] == 'MESH' and o['visible'] and o['name'] not in exclude]
chosen = ['Lord_R14_Lamellar_Torso', 'Male_Peasant_Body', 'Varangian_Armour_Throat',
          'Lord_R17_Neck_and_Upper_Chest_Guard', 'Lord_Helmet_Cylinder.001', 'Chest clasp disk']
baseline = json.loads((ROOT / 'input_fit_review/arrays_v2/localization.json').read_text())['records']
result = {}
for n in chosen:
    i = names.index(n)
    q, t = s['world_' + str(i)], s['triangles_' + str(i)]
    pairs, broad = crossings(current[triangles], q[t])
    records = []
    old_pairs = {(r['cloth_triangle'], r['body_evaluated_triangle']) for r in baseline if r['object'] == n}
    for a, b in sorted(pairs):
        ids = triangles[a]
        records.append({'cloth_triangle': int(a), 'cloth_ids': ids.tolist(),
                        'rows': (ids // 37).tolist(), 'columns': (ids % 37).tolist(),
                        'pin_adjacent': bool(np.any(ids < 37)), 'new_pair': (a, b) not in old_pairs,
                        'coordinates': current[ids].tolist(), 'body_triangle': int(b),
                        'body_vertex_ids': t[b].tolist()})
    groups = {}
    for label in ['pin_adjacent', 'free']:
        rows = [r for r in records if r['pin_adjacent'] == (label == 'pin_adjacent')]
        if not rows:
            continue
        ids = sorted({i for r in rows for i in r['cloth_ids']})
        groups[label] = {'pairs': len(rows), 'new_pairs': sum(r['new_pair'] for r in rows),
                         'rows': sorted({i // 37 for i in ids}), 'columns': sorted({i % 37 for i in ids}),
                         'vertex_ids': ids, 'bounds': [current[ids].min(0).tolist(), current[ids].max(0).tolist()]}
    result[n] = {'pairs': len(pairs), 'broad_pairs': broad, 'classes': groups, 'records': records}
    print(n, json.dumps({'pairs': len(pairs), 'classes': groups}), flush=True)
report = {'status': 'Actual V6 input initial contact localization; no native simulation claims',
          'source_sha256': inv['source_sha256'], 'source_capture_sha256': sha(capture),
          'fit_input_npz_sha256': sha(fitpath), 'frame': 240, 'pin_exact': True, 'xz_exact': True,
          'maximum_displacement_m': float(np.linalg.norm(current - original, axis=1).max()),
          'objects': result,
          'predicate': 'Actual triangle two-sided inclusive segment-face crossing; not closed-volume or coplanar certificate.'}
(OUT / 'receipt.json').write_text(json.dumps(report, indent=2) + '\n')
print('COMPLETE', OUT, flush=True)
