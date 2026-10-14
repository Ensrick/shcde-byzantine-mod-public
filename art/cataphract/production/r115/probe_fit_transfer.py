"""Read-only per-action compatibility for approved distal cuff coordinate patches.

Coordinates alone do not authorize a transfer: compare UV/topology, selected
deform weights and real bind matrices. Report mismatches rather than adapting
by object-name guessing. Does not write a scene, pose or hand vertex.
"""
from pathlib import Path
import bpy, sys, json
import numpy as np

H = Path(__file__).resolve().parent; R = H.parents[3]
sys.path.insert(0, str(R / 'art/cataphract/review/relaxed_idle_r109'))
import native as n
read = lambda p: json.loads(p.read_text(encoding='utf8'))
inputs = read(H / 'inputs.json')
approved = next(x for x in inputs['actions'] if x['action'] == 'rest')
left = read(R / 'art/cataphract/review/variant_fit_finish_r114/fit_receipt.json')
right = read(R / 'art/cataphract/review/wrist_connection_r111/_work/reference_patch.json')
out = H / 'fit_transfer_preflight.json'; assert not out.exists()

def signature(o, ids, rig):
    groups = {g.index: g.name for g in o.vertex_groups}
    rows = [{groups[g.group]: g.weight for g in o.data.vertices[int(i)].groups if groups[g.group] in rig.data.bones and rig.data.bones[groups[g.group]].use_deform} for i in ids]
    used = sorted({name for row in rows for name in row})
    return {'topology_uv_material_indices': n.c.digest({'edges': [list(e.vertices) for e in o.data.edges],
              'faces': [list(p.vertices) for p in o.data.polygons],
              'uv': {uv.name: [list(v.uv) for v in uv.data] for uv in o.data.uv_layers},
              'material_indices': [p.material_index for p in o.data.polygons]}),
            'selected_deform_weights': n.c.digest(rows),
            'actual_rest_bind': n.c.digest({name: n.c.matrix(rig.data.bones[name].matrix_local) for name in used}),
            'used_bones': used}

assert n.sha(R / approved['scene']) == approved['sha256']
bpy.ops.wm.open_mainfile(filepath=str(R / approved['scene']))
rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
hand = bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2']
hand_coordinates = n.c.digest([list(v.co) for v in hand.data.vertices])
references = {}
for name, patch in left['parts'].items():
    role = 'boots' if name.endswith('boots') else 'Torso'
    rname = next(x for x in right['parts'] if x.endswith(role))
    rp = right['parts'][rname]
    ids = sorted(set(patch['changed_vertex_ids']) | set(rp['changed_vertex_ids']))
    references[role] = {'signature': signature(bpy.data.objects[name], ids, rig), 'ids': ids,
                        'left': patch, 'right': rp}
results = []
for item in inputs['actions']:
    path = R / item['scene']; assert n.sha(path) == item['sha256']
    bpy.ops.wm.open_mainfile(filepath=str(path))
    rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
    hand = bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2']
    row = {'action': item['action'], 'source_sha256': item['sha256'],
           'original_hand_coordinates_match': n.c.digest([list(v.co) for v in hand.data.vertices]) == hand_coordinates,
           'parts': {}}
    for role, ref in references.items():
        obs = [o for o in bpy.context.scene.objects if o.name.endswith('Full_Original_' + role)]
        assert len(obs) == 1
        o = obs[0]; actual = signature(o, ref['ids'], rig)
        part = {'object': o.name, 'same_topology_UV_and_material_indices': actual['topology_uv_material_indices'] == ref['signature']['topology_uv_material_indices'],
                'same_selected_deform_weights': actual['selected_deform_weights'] == ref['signature']['selected_deform_weights'],
                'same_actual_rest_bind': actual['actual_rest_bind'] == ref['signature']['actual_rest_bind'], 'coordinate_states': {}}
        for side, original_key, final_key in [('left', 'original', 'final'), ('right', 'original_positions', 'final_positions')]:
            patch = ref[side]; ids = patch['changed_vertex_ids']
            co = np.array([o.data.vertices[i].co[:] for i in ids], np.float32)
            old, new = np.array(patch[original_key], np.float32), np.array(patch[final_key], np.float32)
            old_error, new_error = float(np.abs(co - old).max()), float(np.abs(co - new).max())
            part['coordinate_states'][side] = {'maximum_original_error_m': old_error, 'maximum_fitted_error_m': new_error,
                'state': 'already_fitted' if new_error < 2e-7 else 'eligible_original' if old_error < 2e-7 else 'MISMATCH'}
        part['compatible_for_coordinate_transfer'] = all(part[k] for k in ['same_topology_UV_and_material_indices', 'same_selected_deform_weights', 'same_actual_rest_bind']) and all(p['state'] != 'MISMATCH' for p in part['coordinate_states'].values())
        row['parts'][role] = part
    row['compatible'] = row['original_hand_coordinates_match'] and all(p['compatible_for_coordinate_transfer'] for p in row['parts'].values())
    row['source_unchanged'] = n.sha(path) == item['sha256']; assert row['source_unchanged']
    results.append(row)
    print('## R115 cuff transfer compatibility', item['action'], row['compatible'], flush=True)
out.write_text(json.dumps({'status': 'READ-ONLY source compatibility; transfer and equipped-motion checks remain separate',
                           'approved_reference_sha256': approved['sha256'], 'actions': results,
                           'all_native_sources_unchanged': True}, indent=2) + '\n', encoding='utf8')
