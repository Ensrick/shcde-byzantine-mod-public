"""Independently reopen source/candidate and compare saved data and full motion."""
import bpy
import hashlib
import json
import sys
import numpy as np
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
sys.path.insert(0, str(REPO / 'art/tools'))
import anim_cookbook as ac
m = json.loads((HERE / 'manifest.json').read_text())

def freeze(value):
    if isinstance(value, bpy.types.ID):
        return ('ID', value.bl_rna.identifier, value.name)
    if isinstance(value, (str, int, bool, float)) or value is None:
        return value
    try:
        return tuple(freeze(x) for x in value)
    except TypeError:
        return str(value)

def props(obj, ignore=()):
    result = {}
    for p in obj.bl_rna.properties:
        if p.identifier in {'rna_type', *ignore} or p.type == 'COLLECTION' or p.is_readonly:
            continue
        result[p.identifier] = freeze(getattr(obj, p.identifier))
    return result

def action_hash(action, exclude_paths=()):
    bag = ac.channelbag(action) if len(action.slots) else None
    digest = hashlib.sha256()
    for c in bag.fcurves if bag else action.fcurves:
        if c.data_path in exclude_paths:
            continue
        digest.update(json.dumps((c.data_path, c.array_index, c.extrapolation, len(c.keyframe_points))).encode())
        for attr in ('co', 'handle_left', 'handle_right'):
            arr = np.empty(len(c.keyframe_points) * 2, dtype=np.float32)
            c.keyframe_points.foreach_get(attr, arr)
            digest.update(arr.tobytes())
        for k in c.keyframe_points:
            digest.update(json.dumps((k.interpolation, k.easing, k.handle_left_type, k.handle_right_type)).encode())
    return digest.hexdigest()

def snapshot(action_names=None):
    result = {'objects': {}, 'meshes': {}, 'actions': {}, 'materials': {}, 'action_inventory': sorted(a.name for a in bpy.data.actions)}
    if action_names is None:
        action_names = {o.animation_data.action.name for o in bpy.data.objects if o.animation_data and o.animation_data.action}
    for o in bpy.data.objects:
        result['objects'][o.name] = {
            'data': o.data.name if o.data else None,
            'props': props(o, ('hide_render', 'matrix_world', 'matrix_local', 'matrix_basis')),
            'hide_render': o.hide_render,
            'basis': freeze(o.matrix_basis),
            'constraints': [props(c) for c in o.constraints],
            'modifiers': [props(c) for c in o.modifiers],
            'active_action': o.animation_data.action.name if o.animation_data and o.animation_data.action else None
        }
        if o.type == 'MESH':
            mesh = o.data
            raw = {
                'vertices': [freeze(v.co) for v in mesh.vertices],
                'faces': [list(p.vertices) for p in mesh.polygons],
                'material_index': [p.material_index for p in mesh.polygons],
                'materials': [x.name if x else None for x in mesh.materials],
                'uv': [[freeze(d.uv) for d in layer.data] for layer in mesh.uv_layers],
                'weights': [[(g.group, g.weight) for g in v.groups] for v in mesh.vertices],
                'groups': [g.name for g in o.vertex_groups]
            }
            result['meshes'][o.name] = hashlib.sha256(json.dumps(raw).encode()).hexdigest()
    for name in sorted(action_names):
        result['actions'][name] = action_hash(bpy.data.actions[name])
    for mat in bpy.data.materials:
        raw = {'props': props(mat), 'nodes': [], 'links': []}
        if mat.node_tree:
            raw['nodes'] = [(n.name, n.bl_idname, props(n), [(s.identifier, freeze(s.default_value)) for s in n.inputs if hasattr(s, 'default_value')]) for n in mat.node_tree.nodes]
            raw['links'] = [(l.from_node.name, l.from_socket.identifier, l.to_node.name, l.to_socket.identifier) for l in mat.node_tree.links]
        result['materials'][mat.name] = raw
    return result

def load(path, digest):
    assert hashlib.sha256(Path(path).read_bytes()).hexdigest() == digest
    bpy.ops.wm.open_mainfile(filepath=path)
    ac.play(bpy.data.objects[m['rig']], bpy.data.actions[m['action']])

def poses():
    rig = bpy.data.objects[m['rig']]
    meshes = sorted((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: o.name)
    bones = sorted(rig.pose.bones, key=lambda b: b.name)
    data = []
    for i in range(801):
        f = 1 + i * .125
        bpy.context.scene.frame_set(int(f), subframe=f % 1)
        bpy.context.view_layer.update()
        digest = hashlib.sha256()
        for element in bones:
            digest.update(element.name.encode())
            digest.update(np.asarray(element.matrix, dtype=np.float32).tobytes())
        for o in meshes:
            digest.update(o.name.encode())
            digest.update(np.asarray(o.matrix_world, dtype=np.float32).tobytes())
        data.append({
            'frame': f,
            'bone_and_object_matrix_digest': digest.hexdigest(),
            'visible_kit': [n for n in ('Vanguard_Javelin_Throw', 'Vanguard_Javelin_Left_B', 'Vanguard_Javelin_Left_C') if not bpy.data.objects[n].hide_render]
        })
        if i % 200 == 0:
            print('## R113 compact pose check', f, len(bones), len(meshes), flush=True)
    return data

load(m['source_scene'], m['source_sha256'])
bpy.context.scene.frame_set(1)
baseline = snapshot()
print('## R113 source snapshot', {k: len(v) for k, v in baseline.items()}, flush=True)
source_poses = poses()
load(m['scene'], m['sha256'])
bpy.context.scene.frame_set(1)
candidate = snapshot(baseline['actions'])
print('## R113 candidate snapshot complete', flush=True)
assert not baseline['objects'][m['hidden_spare']]['hide_render']
assert candidate['objects'][m['hidden_spare']]['hide_render']
candidate['objects'][m['hidden_spare']]['hide_render'] = False
assert candidate['objects'][m['hidden_spare']]['active_action'] == m['hidden_spare_action']
candidate['objects'][m['hidden_spare']]['active_action'] = m['source_spare_action']
candidate['action_inventory'].remove(m['hidden_spare_action'])
assert action_hash(bpy.data.actions[m['hidden_spare_action']], ('hide_render',)) == action_hash(bpy.data.actions[m['source_spare_action']], ('hide_render',))
hidden_curve = next(c for c in ac.channelbag(bpy.data.actions[m['hidden_spare_action']]).fcurves if c.data_path == 'hide_render')
assert all(hidden_curve.evaluate(1 + i * .125) == 1 for i in range(801))
assert baseline == candidate, 'Unexpected data/model/material/curve change.'
candidate_poses = poses()
for source, current in zip(source_poses, candidate_poses):
    expected = source['visible_kit'].copy()
    expected.remove(m['hidden_spare'])
    assert current['visible_kit'] == expected, (current['frame'], expected, current['visible_kit'])
    source['visible_kit'] = expected
    assert source == current, ('Unexpected sampled motion difference', current['frame'])
result = {
    'sha256': m['sha256'], 'source_sha256': m['source_sha256'],
    'samples': len(candidate_poses), 'all_original_active_action_curves_exact': True,
    'original_active_action_count': len(baseline['actions']),
    'original_action_inventory_count': len(baseline['action_inventory']),
    'spare_copy_other_curves_exact': True,
    'all_mesh_uv_weights_materials_exact': True,
    'all_sampled_bone_and_object_matrices_exact': True,
    'hidden_spare_only': m['hidden_spare'], 'gates_passed': True,
    'rows': [{'frame': r['frame'], 'visible_javelins': r['visible_kit']} for r in candidate_poses],
    'scope': 'Active body/equipment curves and source model/materials compared; original inactive action-name inventory retained, not all inactive curve values rehashed. Spare B uses an isolated action copy with only hide_render keys changed.801 exact bone/mesh matrices and actual visibility states. No new contact surfaces; inherits R111 sampled contact/grip limits. Not native ammo handoff, reload animation, gameplay or author approval.'
}
(HERE / 'saved_checks.json').write_text(json.dumps(result, indent=2) + '\n')
print('## R113 saved data and801 poses exact; spare B hidden only', flush=True)
