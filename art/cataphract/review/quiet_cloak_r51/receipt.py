"""Hash completed R51 artifacts and summarize existing full-cycle evidence."""
import hashlib
import json
from pathlib import Path

H = Path(__file__).resolve().parent
R = H.parents[3]
W = Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/quiet_cloak_r51')


def read(name):
    return json.loads((H / name).read_text(encoding='utf-8'))


def sha(path):
    result = hashlib.sha256()
    with path.open('rb') as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b''):
            result.update(block)
    return result.hexdigest()


capture = read('capture_receipt.json')
manifest = read('manifest.json')
verified = read('verify_manifest.json')
preview = read('preview_scene.json')
reopened = read('preview_reopen_check.json')
closure = read('loop_closure.json')
assert len(manifest['checks']) == len(verified['checks']) == 33
for check in manifest['checks'] + verified['checks']:
    assert check['leg_vertices'] == 4482 and check['leg_triangles'] == 7838
    assert not any(check['armor_vs_leg_triangle_pairs'].values())
assert len(manifest['post_render_checks']) == 128
assert max(c['pose_drift'] for c in manifest['post_render_checks']) == 0
assert all(c['arm_guard']['pass'] for c in manifest['protected_pose_checks'])
assert len(reopened['checks']) == 33
assert all(c['native_guard']['pass'] for c in reopened['checks'])
maximum_error = max(e for c in reopened['checks']
                    for e in c['keyed_physics_max_coordinate_error'].values())
assert maximum_error < 1e-6

protected = {
    'mounted_source': (R / capture['source']['scene'], capture['source']['scene_sha256']),
    'native_walk_source': (R / capture['donor'], capture['donor_sha256']),
    'gait_recipe': (R / 'art/cataphract/review/walk_current_r49/render.py', capture['gait_recipe_sha256']),
    'animated_preview': (Path(preview['scene']), preview['sha256']),
    'raw_physics': (W / 'native_physics_raw.npz', closure['native_sha256']),
    'closed_loop_physics': (W / 'native_physics_loop.npz', closure['loop_sha256']),
}
artifacts = {}
for name, (path, expected) in protected.items():
    actual = sha(path)
    assert actual == expected, (name, actual, expected)
    artifacts[name] = {'path': path.as_posix(), 'sha256': actual}
assert reopened['saved_scene_sha256'] == preview['sha256']
media = {}
for path in sorted((W / 'review').iterdir()):
    if path.suffix.lower() in {'.png', '.jpg', '.gif'}:
        media[path.name] = {'path': path.as_posix(), 'bytes': path.stat().st_size,
                            'sha256': sha(path)}
assert len([p for p in media if p.endswith('.gif')]) >= 4
receipt = {
    'status': 'PROPOSED; local visual review complete, author verdict pending',
    'installed': False,
    'scope': 'Current mace/small-round Black assembly, one native walking cycle only',
    'artifacts': artifacts,
    'media': media,
    'evidence': {
        'geometry_samples': 33, 'selected_leg_vertices': 4482,
        'selected_leg_triangles': 7838, 'bard_leg_triangle_intersections': 0,
        'production_renders': 128, 'maximum_post_render_pose_drift': 0,
        'saved_scene_reopen_samples': 33,
        'maximum_reopened_cloth_coordinate_error': maximum_error,
        'original_native_guards_pass': True,
        'effective_source_materials_retained': verified['effective_material_bindings'],
        'seam_edit': closure,
        'secondary_motion_comparison': read('motion_comparison.json'),
        'plume_closeup': read('plume_close_manifest.json'),
    },
    'visual_review': 'All 32 frames from side, quarter, game and cloak/plume cameras inspected; front/back and red/blue stills checked. Lamellar texture restored; heavy silhouette and restrained secondary motion retained.',
    'remaining': ['Author gait/weight/wind/color verdict', 'Other equipment and actions',
                  'Sprite export and runtime team tint calibration', 'Game integration and QA'],
}
(H / 'review_receipt.json').write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf-8')
print(json.dumps({'status': receipt['status'], 'media_files': len(media),
                  'geometry_samples': 33, 'production_renders': 128}))
