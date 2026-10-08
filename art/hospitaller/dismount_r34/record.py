"""Path-free complete review receipts; author/visual approval remains separate."""
import argparse
import hashlib
import json
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument('--candidate', type=Path, required=True)
p.add_argument('--raw', type=Path, required=True)
p.add_argument('--media', type=Path, required=True)
p.add_argument('--decoded', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
a = p.parse_args()
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
read = lambda path: json.loads(path.read_text())
build = read(a.candidate / 'build.json')
audit = read(a.candidate / 'audit.json')
render = read(a.raw / 'render.json')
media = read(a.media / 'media.json')
decoded = read(a.decoded / 'manifest.json')
assert len(build['native_metrics']) == 144 and build['actual_contacts'] == 35
assert build['object_collision'] and build['self_collision'] and not build['post_bake_projection']
assert sha(a.candidate / build['candidate']) == build['candidate_sha256']
assert {r['candidate_sha256'] for r in (build, audit, render, media)} == {build['candidate_sha256']}
assert all(not audit[k] for k in ('mesh_errors', 'action_errors', 'rest_errors', 'material_errors', 'image_errors', 'enabled_physics'))
assert len(render['images']) == 1152 and render['frames'] == list(range(1, 145))
assert all(r['frames'] == 144 for r in decoded['decoded'])
assert len(decoded['decoded']) == 2 and sum(len(r['pages']) for r in decoded['decoded']) == 32
for row in decoded['decoded']:
    assert sha(a.media / row['gif']) == row['sha256'] == media['files'][row['gif']]['sha256']
    assert row['durations_ms'] == media['durations_ms']
for row in render['images']:
    assert sha(a.raw / row['name']) == row['sha256']
a.out.mkdir(parents=True, exist_ok=False)
def save(name, value):
    (a.out / name).write_text(json.dumps(value, indent=2) + '\n')
for name, value in (('build.json', build), ('audit.json', audit), ('render.json', render),
                    ('media.json', media), ('decode.json', decoded),
                    ('self_contacts.json', read(a.candidate / 'self_contacts.json'))):
    save(name, value)
save('recipe.json', {path.name: sha(path) for path in sorted((a.candidate / 'recipe').glob('*.py'))})
save('native_a_rejection.json', read(a.candidate.parent / 'native-a/build.json'))
save('manifest.json', dict(state='PROPOSED; author dismount verdict pending',
    approved_mount_sha256=build['source_sha256'], candidate_sha256=build['candidate_sha256'],
    native_samples_sha256=sha(a.candidate / 'dismount_r34_native.npz'),
    display_samples_sha256=sha(a.candidate / 'dismount_r34_display.npz'),
    source_motion_sha256=sha(a.candidate / 'source_motion.npz'),
    first_display_join_error_m=build['first_display_join_error_m'],
    maximum_edge_ratio=max(r['maximum_edge_ratio'] for r in build['native_metrics']),
    maximum_bvh_self_pairs=max(r['bvh_self_pairs'] for r in build['native_metrics']),
    fps=24, retained_frames=144, views=render['views'],
    method='Exact reversed current body/equipment, fresh forward-time softly guided cape/all35 contacts',
    raw_artifacts='Private outside-Git candidate and review directories',
    visual_review='See ../review_coverage.json, not inferred from receipt assertions',
    protected_source_approval='R33 shown mounting only, source515bd553/approval7fe84b9d',
    game_export_install='NOT performed'))
print('R34_COMPLETE_EVIDENCE_PASS', flush=True)
