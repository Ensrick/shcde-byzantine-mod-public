"""Separate forward-thrust cuff fitting using its own actual native bind.

Transfer the approved fitted wrist-local shape, not incompatible raw bind-mesh
coordinates. Original hand/pose/action/weights/materials/equipment remain.
No other source scene or shield mount is changed by this diagnostic candidate.
"""
from pathlib import Path
import bpy, json, sys
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
H = Path(__file__).resolve().parent; R = H.parents[3]; W = H / '_work/forward_cuffs'
W.mkdir(parents=True, exist_ok=True)
sys.path[:0] = [str(R / 'art/cataphract/review/relaxed_idle_r109'), str(R / 'art/cataphract/review/wrist_connection_r111')]
import native as n
from wrist_metrics import surface
read = n.read
inputs = read(H / 'inputs.json'); ref = next(x for x in inputs['actions'] if x['action'] == 'rest')
src = next(x for x in inputs['actions'] if x['action'] == 'medium_lance')
left = read(R / 'art/cataphract/review/variant_fit_finish_r114/fit_receipt.json')
right = read(R / 'art/cataphract/review/wrist_connection_r111/_work/reference_patch.json')
destination = W / 'Cataphract_Forward_Current_Cuffs.blend'; assert not destination.exists()

def skin(o, vertex):
    mod = next(x for x in o.modifiers if x.type == 'ARMATURE')
    assert not mod.use_deform_preserve_volume and not mod.vertex_group
    rig = mod.object; names = {g.index: g.name for g in o.vertex_groups}
    matrices, weights = [], []
    for g in vertex.groups:
        name = names[g.group]
        if name in rig.data.bones and rig.data.bones[name].use_deform and g.weight > 0:
            matrices.append(np.array(rig.matrix_world @ rig.pose.bones[name].matrix @ rig.data.bones[name].matrix_local.inverted() @ rig.matrix_world.inverted() @ o.matrix_world))
            weights.append(g.weight)
    assert weights
    return np.average(matrices, axis=0, weights=weights)

assert n.sha(R / ref['scene']) == ref['sha256']
bpy.ops.wm.open_mainfile(filepath=str(R / ref['scene'])); s = bpy.context.scene; s.frame_set(0); bpy.context.view_layer.update()
rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']; targets = {}
for name, lp in left['parts'].items():
    role = 'boots' if name.endswith('boots') else 'Torso'
    rp = next(p for key, p in right['parts'].items() if key.endswith(role))
    ob = bpy.data.objects[name]
    targets[role] = {}
    for side, patch in [('l', lp), ('r', rp)]:
        ids = patch['changed_vertex_ids']
        inv = np.array((rig.matrix_world @ rig.pose.bones['hand_' + side].matrix).inverted())
        xyz = np.array([(skin(ob, ob.data.vertices[i]) @ np.r_[ob.data.vertices[i].co[:], 1]) for i in ids])
        targets[role][side] = {'ids': ids, 'wrist_local_targets': (xyz @ inv.T)[:, :3]}
assert n.sha(R / src['scene']) == src['sha256']
bpy.ops.wm.open_mainfile(filepath=str(R / src['scene'])); s = bpy.context.scene; s.frame_set(0); bpy.context.view_layer.update()
rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']; hand = bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2']
before = n.protected(); exact_hand = n.c.mesh_hash(hand, exclude_group=right['mask_group'])
group = hand.vertex_groups[right['mask_group']]; original_visibility = {}
for i in right['restored_mask_vertices']:
    value = next((g.weight for g in hand.data.vertices[i].groups if g.group == group.index), 0)
    assert abs(value - 1) < 1e-6 or abs(value - right['old_mask_weights'][str(i)]) < 1e-6
    original_visibility[i] = value
    group.add([i], 1, 'REPLACE')
parts = {}; reconstruction_max = 0
for role, sides in targets.items():
    ob = next(o for o in s.objects if o.name.endswith('Full_Original_' + role))
    old = np.array([v.co[:] for v in ob.data.vertices], np.float32); ids = set()
    # Validate the actual skin operator against a fresh evaluated surface with
    # raw vertex IDs. No imported skeleton/weight assumptions.
    actual, tri, raw, ws = surface(ob); lookup = {int(i): k for k, i in enumerate(raw)}
    for side, spec in sides.items():
        hand_matrix = np.array(rig.matrix_world @ rig.pose.bones['hand_' + side].matrix)
        world = np.c_[spec['wrist_local_targets'], np.ones(len(spec['ids']))] @ hand_matrix.T
        for i, desired in zip(spec['ids'], world):
            assert i in lookup
            m = skin(ob, ob.data.vertices[i])
            error = float(np.abs((m @ np.r_[old[i], 1])[:3] - actual[lookup[i]]).max())
            assert error < 3e-6, ('Actual skin reconstruction', ob.name, i, error)
            reconstruction_max = max(reconstruction_max, error)
            ob.data.vertices[i].co = (np.linalg.inv(m) @ desired)[:3]; ids.add(i)
    ob.data.update(); bpy.context.view_layer.update()
    changed = sorted(ids); final = np.array([v.co[:] for v in ob.data.vertices], np.float32)
    fixed = np.setdiff1d(np.arange(len(old)), changed); assert np.array_equal(old[fixed], final[fixed])
    parts[ob.name] = {'changed_vertex_ids': changed, 'original': old[changed].tolist(), 'final': final[changed].tolist()}
after = n.protected()
for field, values in before.items():
    assert all(after[field].get(name) == value for name, value in values.items() if field != 'meshes' or name not in set(parts) | {hand.name}), field
assert n.c.mesh_hash(hand, exclude_group=right['mask_group']) == exact_hand
# Save a separate fitting trial first, preserving every source action/cache.
s.frame_set(0); bpy.context.view_layer.update(); bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(destination), compress=True)
receipt = {'status': 'PROPOSED source-specific fitting, whole-action check/visual review required',
           'reference': ref['scene'], 'reference_sha256': ref['sha256'], 'source': src['scene'], 'source_sha256': src['sha256'],
           'scene': destination.relative_to(R).as_posix(), 'scene_sha256': n.sha(destination),
           'parts': parts, 'restored_original_wrist_visibility': original_visibility,
           'actual_skin_operator_error_m': reconstruction_max, 'protected_before': before,
           'hand_excluding_only_visibility_group_sha256': exact_hand,
           'scope': 'Approved fitted wrist-local cap shape mapped through actual source hand frame and source linear skin inverse. Existing cuff vertices only. Original topology/UV/material/deform weights, complete original fist, all joints/actions/cloth, helmet, weapon and shield unchanged. No install/export approval.'}
(H / 'forward_cuff_receipt.json').write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf8')
print('## R115 source-specific forward cuff trial saved', n.sha(destination), flush=True)
