"""Portable partial-trial receipts; do not promote failed mounting clearance."""
import argparse
import hashlib
import json
from pathlib import Path
p = argparse.ArgumentParser()
p.add_argument('--private', type=Path, required=True)
p.add_argument('--downloads', type=Path, required=True)
p.add_argument('--palette', type=Path, required=True)
a = p.parse_args()
here = Path(__file__).resolve().parent
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
root = a.private / 'trial-e'
audit = json.loads((root / 'audit.json').read_text())
assets = json.loads((root / 'assets.json').read_text())
render = json.loads((root / 'review-raw/render.json').read_text())
media = json.loads((root / 'review/media.json').read_text())
candidate = audit['candidate_sha256']
assert candidate == assets['candidate_sha256'] == render['candidate_sha256'] == media['candidate_sha256']
assert audit['contact_gate'] == 'FAIL' and not assets['different_materials'] and not assets['different_images']
receipts = []
for name in ('trial-e/build.json', 'trial-e/audit.json', 'trial-e/assets.json', 'trial-e/review-raw/render.json',
             'trial-e/review/media.json', 'before-raw/render.json', 'trial-e/unobstructed-raw/render.json',
             'trial-e/unobstructed-review/media.json'):
    path = a.private / name
    receipts.append(dict(path_base='private_review', path='hospitaller-mount-clearance-r27/' + name, sha256=sha(path)))
outputs = []
for name, info in media['files'].items():
    path = a.downloads / name
    assert sha(path) == info['sha256']
    outputs.append(dict(path_base='downloads', path=name, **info))
result = dict(schema='byzantine_review_manifest/1', state='PROPOSED', scope='Partial mounting clearance trial; reviewable full action, unresolved contacts',
    selected_action=None, candidate_sha256=candidate, candidate_label='R27 E', whole_action_complete=False,
    candidate=dict(path_base='private_review', path='hospitaller-mount-clearance-r27/trial-e/crusader_mount_clearance_r27.blend', sha256=candidate),
    source_sha256=audit['source_sha256'], accepted_angle_approval='art/hospitaller/mount_belt_r26/angle_approval.json',
    angle_approval_commit='95354a78', preserved={**audit['preserved'], 'materials':assets['material_count'], 'packed_images':assets['packed_image_count']},
    measurements={k:audit[k] for k in ('half_frame_samples', 'surface_samples', 'contact_target_max_matrix_error',
        'finger_basis_max_matrix_error', 'connected_joint_max_gap_m', 'standing_angle_max_matrix_error',
        'endpoint_mount_max_matrix_error', 'native_control_max_half_frame_step_degrees', 'sheath_min_z_m')},
    contact_gate='FAIL', contact_phases=sum(bool(row['contacts']) for row in audit['contacts']),
    live_simulation=audit['live_simulation'], renderer={k:render[k] for k in ('renderer', 'device', 'samples', 'views', 'frames', 'fps', 'game_timing_verified')},
    palette_sha256=sha(a.palette), media=outputs, receipts=receipts,
    inspection=['Decoded front/left and rear/right GIF phase sheets', 'Matched before/after complete-material sheet',
                'Three-view unobstructed actual-material arm/saddle/belt phase sheet'],
    inputs=[dict(path_base='repo', path='art/hospitaller/mount_clearance_r27/' + path.name, sha256=sha(path))
        for path in sorted(here.iterdir()) if path.suffix in ('.md', '.py', '.json') and path.name != 'manifest.json'] +
        [dict(path_base='repo', path=name, sha256=sha(here.parents[2] / name)) for name in
         ('art/hospitaller/mounted_posture_r14/fit.py', 'art/reference_workflow/checks/compare_preservation.py')],
    verdict=None, limitations=audit['limitations'] + ['No new cloth bake, dismount, sprites, installation or live game test',
        'Inherited grey/weak heraldry appearance during ascent remains an unverified coordinate/paint issue',
        'WSU mounting reference inherited; no suitable local Mount donor in rechecked UAL/KayKit library',
        'Paid rider and horse CC BY-NC-SA restrictions remain; private review only'])
(here / 'manifest.json').write_text(json.dumps(result, indent=2) + '\n')
print('Partial trial recorded; contact gate FAIL and action authority unchanged.', flush=True)
