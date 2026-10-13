"""Read-only finite rear envelope from frozen native frame240 arrays."""
import hashlib
import json
from pathlib import Path

import numpy as np

ROOT = Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r35')
OWN = Path(__file__).resolve().parent
OUT = ROOT / 'input_fit_review/posterior_requirement_v1'
OUT.mkdir(parents=True, exist_ok=False)
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
capture = ROOT / 'input_fit_review/diagnostic_v1/source_surfaces.npz'
inventory = json.loads((ROOT / 'source/inventory.json').read_text())
localization = json.loads((ROOT / 'input_fit_review/arrays_v2/localization.json').read_text())
data = np.load(capture)
original = data['positions']
triangles = data['triangles']
exclude = {'Ground', 'CC0_Eyes', 'CC0_Eyebrows', 'Lord_Helmet_Lips_Jan_27', 'Lord_Mace'}
attachments = {'Lord_Helmet_Cylinder.001', 'Lord_R17_Neck_and_Upper_Chest_Guard', 'Chest clasp disk'}
names = [o['name'] for o in inventory['objects'] if o['type'] == 'MESH' and o['visible'] and o['name'] not in exclude]
surfaces = {n: (data['world_' + str(i)], data['triangles_' + str(i)])
            for i, n in enumerate(names) if 'world_' + str(i) in data.files}
assert np.array_equal(original, np.load(ROOT / 'native_v1/initial.npz')['positions'])
assert inventory['source_sha256'] == '5cb2f6f0f20a20b11ae9daa0dc6070066196f43e35075b64737ecedd3a760fe4'
margin = .014
footprint_tolerance = .003
records = []
seen = set()
for contact in localization['records']:
    n, a = contact['object'], contact['cloth_triangle']
    if contact['classification'] != 'free' or n in attachments or (n, a) in seen:
        continue
    seen.add((n, a))
    q, t = surfaces[n]
    body = q[t]
    lo, hi = body.min(1), body.max(1)
    ids = triangles[a]
    p = original[ids]
    pmin, pmax = p.min(0), p.max(0)
    selected = ((lo[:, 0] <= pmax[0] + footprint_tolerance)
                & (hi[:, 0] >= pmin[0] - footprint_tolerance)
                & (lo[:, 2] <= pmax[2] + footprint_tolerance)
                & (hi[:, 2] >= pmin[2] - footprint_tolerance))
    assert selected.any()
    chosen = int(np.flatnonzero(selected)[np.argmax(hi[selected, 1])])
    target = float(hi[chosen, 1]) + margin
    offsets = np.maximum(0., target - original[ids, 1])
    records.append({'object': n, 'cloth_triangle': int(a), 'cloth_ids': ids.tolist(),
                    'rows': (ids // 37).tolist(), 'columns': (ids % 37).tolist(),
                    'target_rear_y_m': target, 'maximum_required_depth_m': float(offsets.max()),
                    'minimum_required_depth_m': float(offsets.min()),
                    'required_depths_m': offsets.tolist(),
                    'envelope_body_triangle': chosen, 'envelope_body_triangle_ids': t[chosen].tolist(),
                    'selected_body_triangles': int(selected.sum())})
checked = {n: q for n, (q, t) in surfaces.items() if n not in attachments}
rear = max(float(q[:, 1].max()) for q in checked.values())
summary = {}
for n in sorted({r['object'] for r in records}):
    rs = [r for r in records if r['object'] == n]
    worst = max(rs, key=lambda r: r['maximum_required_depth_m'])
    summary[n] = {'contacted_unique_cloth_triangles': len(rs),
                  'maximum_required_depth_m': worst['maximum_required_depth_m'],
                  'target_rear_y_at_max_m': worst['target_rear_y_m'],
                  'worst_triangle': worst['cloth_triangle'], 'worst_ids': worst['cloth_ids'],
                  'worst_rows': worst['rows'], 'worst_columns': worst['columns'],
                  'body_rear_y_m': float(checked[n][:, 1].max())}
report = {'status': 'READ-ONLY finite input envelope; native fit/physics acceptance pending',
          'source_sha256': inventory['source_sha256'], 'native_capture_sha256': sha(capture),
          'source_input_sha256': sha(ROOT / 'native_v1/initial.npz'),
          'frozen_recipe_sha256': sha(OWN / 'posterior_requirement.py'), 'frame': 240,
          'margin_m': margin, 'footprint_tolerance_m': footprint_tolerance,
          'global_body_rear_y_m': rear, 'source_cloth_minimum_y_m': float(original[:, 1].min()),
          'conservative_global_bound_m': rear + margin - float(original[:, 1].min()),
          'summary': summary, 'records': records,
          'contract': 'Uniform posterior lift target for each actually intersecting free source triangle. Actual object triangles selected by the same fixed X/Z footprint, expanded3mm. Actual selected rearY plus14mm is finite and conservative; every corner raised to at least this target is posterior to all selected body points. This records source first-step requirements only; iterative neighbors and all-object crossings still require native fit review. No model mutations, new Blender job, geometry save, pins or body edits.',
          'limits': 'AABB footprint is conservative; not an exact projected silhouette or minimum-offset proof. Triangle surface intersections do not prove closed-volume clearance. Global boot rearY bound is a sanity bound, not a per-shoulder target. The new input may change drape and requires native visual review.'}
(OUT / 'receipt.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps({k: v for k, v in report.items() if k not in {'records', 'contract', 'limits'}}, indent=2))
