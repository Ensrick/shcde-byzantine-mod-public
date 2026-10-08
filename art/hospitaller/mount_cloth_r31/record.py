"""Bind private diagnostics and reviewed media without publishing local paths."""
import argparse
import hashlib
import json
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument('--root',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
p.add_argument('--coverage',type=Path,required=True)
a = p.parse_args()
assert not a.out.exists()
here = Path(__file__).resolve().parent

def load(path):
    return json.loads(path.read_text())

def ref(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda:stream.read(1024*1024),b''):
            digest.update(chunk)
    return dict(sha256=digest.hexdigest(),bytes=path.stat().st_size)

trials = {}
for folder,state in [('cotton-a','FAILED'),('sewn-b','FAILED'),
                     ('contact-vector-c','DIAGNOSTIC_NOT_DELIVERED'),('sewn-self-d','PROPOSED')]:
    root = a.root/folder
    build = load(root/'build.json')
    probe = load(root/'probe.json')
    phases = list(probe['frames'].values())
    assert ref(root/'crusader_mount_cape_r31.blend')['sha256'] == build['candidate_sha256']
    assert ref(root/'native_samples.npz')['sha256'] == build['samples_sha256']
    reports = {}
    for name in ['build.json','setup.json','probe.json','climb-probe.json',
                 'audit.json','assets.json','review-raw/render.json',
                 'key-raw/render.json','climb-raw/render.json','review/media.json',
                 'decoded/manifest.json']:
        if (root/name).exists():
            reports[name] = ref(root/name)
    trials[folder] = dict(state=state,scene_sha256=build['candidate_sha256'],
        native_sha256=build['samples_sha256'],recipe_sha256=build['recipe_sha256'],
        settings=build['settings'],reports=reports,
        native_frames_checked=len(phases),
        native_self_pairs_max=max(v['raw']['self_crossing_pairs'] for v in phases),
        native_self_crossing_frames=sum(v['raw']['self_crossing_pairs']>0 for v in phases),
        edge_ratio_max=max(v['raw']['edge_ratio_max'] for v in phases),
        detailed_outer_pairs_max=max(v['detailed_outer_self_pairs'] for v in phases))

root = a.root/'sewn-self-d'
build,audit,assets,media = [load(root/name) for name in ['build.json','audit.json','assets.json','review/media.json']]
assert audit['candidate_sha256'] == assets['candidate_sha256'] == media['candidate_sha256'] == build['candidate_sha256']
assert not audit['mesh_errors'] and not audit['action_errors'] and audit['rest_equal']
assert not audit['enabled_physics'] and audit['maximum_pose_basis_difference'] < 1e-5
assert audit['maximum_prop_matrix_difference'] < 1e-5 and audit['native_display_playback_max_m'] < 1e-5
assert not assets['different_materials'] and not assets['different_images']
coverage = load(a.coverage)
decoded = load(root/'decoded/manifest.json')
assert coverage['candidate_sha256'] == build['candidate_sha256']
assert set(coverage['opened_pages']) == set(row['name'] for gif in decoded['decoded'] for row in gif['pages'])
files = {name:ref(root/'review'/name) for name in media['files']}
assert files == media['files']
comparison = a.root/'Crusader_Mount_Cape_R31_Before_After.png'
files[comparison.name] = ref(comparison)
report = dict(state='PROPOSED',author_approval=False,
    rejected_source=dict(commit='fb6bd9e0',scene_sha256=build['source_sha256'],
        verdict='From the moment he starts getting up his cape is messed up'),
    protected=['R28 resting shield fit only','R26 sword/scabbard angle only',
               'Original rider, horse, equipment, actions, material and packed images',
               'Unchanged R29 mantle, not newly approved'],trials=trials,
    selected='sewn-self-d',palette_sha256=media['palette_sha256'],media=files,
    checks={key:audit[key] for key in ['mesh_count','action_count','bone_count','half_frame_pose_samples',
        'maximum_pose_basis_difference','maximum_prop_matrix_difference','native_display_playback_max_m',
        'collar_error_max_m','actual_collider_max_error_m','contact_frames_with_crossings']},
    assets={key:assets[key] for key in ['material_count','packed_image_count']},
    pixel_coverage=coverage,recipe_files={path.name:ref(path) for path in here.glob('*.py')},
    helper_files={name:ref(here.parent/name) for name in ['mount_cloth_r29/cloth.py',
        'mount_cloth_r29/audit.py','mount_clearance_r27/assets.py',
        'mount_clearance_r27/render.py','mount_clearance_r27/compose.py']},
    limitations=['Residual native/detail intersections disclosed; not collision-free',
        'Solver mass is not calibrated physical kilograms','Source24fps, not tested carrier timing',
        'Author review pending; no dismount, export, launch or installation'])
assert not any(marker in json.dumps(report) for marker in ['C:/Users/','D:/','C:\\\\Users\\\\'])
encoded = json.dumps(report,indent=2)+'\n'
assert len(encoded.encode()) < 50_000
a.out.write_text(encoded)
print(json.dumps(dict(manifest=ref(a.out),checks=report['checks'],assets=report['assets'])))
