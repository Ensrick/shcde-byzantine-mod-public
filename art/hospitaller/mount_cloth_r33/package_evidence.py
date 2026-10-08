"""Package path-free observations; never assign visual approval automatically."""
import argparse
import hashlib
import json
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument('--scratch', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
a = p.parse_args()
a.out.mkdir(parents=True, exist_ok=False)
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
read = lambda path: json.loads(path.read_text())


def save(name, value):
    (a.out / name).write_text(json.dumps(value, indent=2) + '\n')


candidate = a.scratch / 'mantle-bound-full-c'
row = read(candidate / 'experiments.json')['rows'][0]
assert row['mode'] == 'mantle_bound' and len(row['phases']) == 144
assert row['object_collision'] and row['self_collision'] and row['collider_count'] == 35
assert row['entry_fit']['fixed_material_correspondence']
save('native.json', dict(
    original_receipt_sha256=sha(candidate / 'experiments.json'),
    raw_sha256=sha(candidate / 'mantle_bound.npz'),
    display_sha256=sha(candidate / 'mantle_bound_display.npz'),
    mode=row['mode'], phases=row['phases'], entry_fit=row['entry_fit'],
    object_collision=row['object_collision'], self_collision=row['self_collision'],
    wind_response=row['wind_response'], collider_count=row['collider_count'],
    maximum_edge_ratio=max(r['edge_ratio_max'] for r in row['phases']),
    maximum_bvh_self_pairs=max(r['self_pairs'] for r in row['phases']),
    frames_with_bvh_self_pairs=sum(bool(r['self_pairs']) for r in row['phases']),
    seconds_bake_and_analysis=row['seconds'],
    limitations=['BVH pairs are broadphase; see separate strict crossing probe',
                 'No physically calibrated textile or author approval claimed']))
for name in ('audit.json', 'self_contacts_with_rows.json'):
    save(name, read(candidate / name))
for source, name in (('bound-full-review/render.json', 'render.json'),
                     ('bound-media/media.json', 'media.json'),
                     ('bound-decoded/manifest.json', 'decode.json')):
    save(name, read(a.scratch / source))
save('recipe.json', {path.name: sha(path) for path in sorted((candidate / 'recipe').glob('*.py'))})
inventory = []
for path in sorted(a.scratch.glob('*/experiments.json')):
    record = read(path)
    inventory.append(dict(directory=path.parent.name, receipt_sha256=sha(path),
        source_sha256=record['source_sha256'],
        rows=[dict(mode=r['mode'], frames=len(r['phases']),
                   maximum_edge_ratio=max(v['edge_ratio_max'] for v in r['phases']),
                   maximum_bvh_self_pairs=max(v['self_pairs'] for v in r['phases']),
                   object_collision=r['object_collision'], self_collision=r['self_collision'],
                   collider_count=r.get('collider_count'),
                   historical_receipt_diagnostic_only=r['diagnostic_only']) for r in record['rows']]))
save('trial_inventory.json', inventory)
print('R33_EVIDENCE', len(inventory), 'immutable trial receipts; author verdict not assigned', flush=True)
