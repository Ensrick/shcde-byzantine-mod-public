"""Prepare scoped verification/approval recipes from checked visibility cases."""
from pathlib import Path

HERE = Path(__file__).resolve().parent
old = HERE.parent / 'javelin_count1_r113'
text = (old / 'verify.py').read_text()
text = text[:text.index("load(m['source_scene']")]
text = text.replace("m = json.loads((HERE / 'manifest.json').read_text())", "m = json.loads((HERE / 'manifest2.json').read_text())\nsample_frames = [1 + i * .125 for i in range(int((m['frames'][1] - 1) / .125) + 1)]")
text = text.replace('for i in range(801):\n        f = 1 + i * .125', 'for i, f in enumerate(sample_frames):')
text = text.replace('R113', 'R114')
text += '''
load(m['source_scene'], m['source_sha256'])
bpy.context.scene.frame_set(1)
baseline = snapshot()
print('## R114 source snapshot', {k: len(v) for k, v in baseline.items()}, flush=True)
source_poses = poses()
for count in (2, 1):
    m = json.loads((HERE / f'manifest{count}.json').read_text())
    load(m['scene'], m['sha256'])
    bpy.context.scene.frame_set(1)
    candidate = snapshot(baseline['actions'])
    hidden_names = [c['object'] for c in m['hidden_spares']]
    for change in m['hidden_spares']:
        name = change['object']
        assert not baseline['objects'][name]['hide_render']
        assert candidate['objects'][name]['hide_render']
        candidate['objects'][name]['hide_render'] = False
        assert candidate['objects'][name]['active_action'] == change['hidden_action']
        candidate['objects'][name]['active_action'] = change['source_action']
        if change['hidden_action']:
            candidate['action_inventory'].remove(change['hidden_action'])
            assert action_hash(bpy.data.actions[change['hidden_action']], ('hide_render',)) == action_hash(bpy.data.actions[change['source_action']], ('hide_render',))
            fc = next(c for c in ac.channelbag(bpy.data.actions[change['hidden_action']]).fcurves if c.data_path == 'hide_render')
            assert all(fc.evaluate(f) == 1 for f in sample_frames)
    assert baseline == candidate, 'Unexpected model/material/curve/attachment change.'
    current_poses = poses()
    for source, current in zip(source_poses, current_poses):
        expected = [n for n in source['visible_kit'] if n not in hidden_names]
        assert current['visible_kit'] == expected and len(expected) == count
        assert source['bone_and_object_matrix_digest'] == current['bone_and_object_matrix_digest']
        assert source['frame'] == current['frame']
    result = {
        'sha256': m['sha256'], 'source_sha256': m['source_sha256'], 'samples': len(current_poses),
        'original_active_action_count': len(baseline['actions']), 'original_action_inventory_count': len(baseline['action_inventory']),
        'mesh_count': len(baseline['meshes']), 'material_count': len(baseline['materials']),
        'all_original_active_action_curves_exact': True, 'spare_copy_other_curves_exact': True,
        'all_mesh_uv_weights_materials_exact': True, 'all_sampled_bone_and_object_matrices_exact': True,
        'hidden_spares_only': hidden_names, 'gates_passed': True,
        'rows': [{'frame': r['frame'], 'visible_javelins': r['visible_kit']} for r in current_poses],
        'scope': 'Original active body/equipment curves, mesh/UV/weights/materials and original action-name inventory compared. Inactive curve values not all rehashed. Complete sampled bone and mesh transforms exact; visibility checked after evaluation at every eighth-frame. No new contact surfaces or grasp changes; inherits R105 contact/grip limits. Not a new anatomical test, native count transition, gameplay or author approval.'
    }
    (HERE / f'saved_checks{count}.json').write_text(json.dumps(result, indent=2) + '\\n')
    print('## R114 exact saved count', count, len(current_poses), 'poses', flush=True)
'''
p = HERE / 'verify.py'
assert not p.exists()
p.write_text(text)

source = (HERE.parent / 'javelin_count2_r112/approve.py').read_text()
source = source.replace('R112', 'R113').replace('r112', 'r113')
source = source.replace('two-javelin', 'last-javelin').replace('Two-javelin', 'Last-javelin')
source = source.replace('javelin_count2_throw', 'javelin_count1_throw').replace('javelin_count2_r113', 'javelin_count1_r113')
source = source.replace('Ok good, next', 'Good! Next?').replace('4c0937c1', '146c8c6e')
source = source.replace('with spare C hidden', 'with both spare B and C hidden').replace('spare C hidden.', 'both spare B and C hidden.')
p = old / 'approve.py'
assert not p.exists()
p.write_text(source)

repo = HERE.parents[3]
marker = b'Vanguard reduced-count relaxed idles R114 and R113 approval'
p = repo / 'WORK_LOG.md'
raw = p.read_bytes()
assert marker not in raw
row = b'| 2026-10-07 | Sol (Codex, Vanguard chat) | Vanguard reduced-count relaxed idles R114 and R113 approval | art/vanguard/animation_review/javelin_idle_counts_r114/, own approval/checklist rows and U-VAN-02 evidence | ACTIVE: record exact last-throw approval; hide spare props only on approved R105 idle, verify and inspect complete two-view/count clips |'
p.write_bytes(raw.rstrip() + b'\n' + row + b'\n')
print('R114 verification recipe and R113 approval recipe prepared.')
