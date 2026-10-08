"""Independently reopen source/candidate and compare saved data and full motion."""
import bpy
import hashlib
import json
import sys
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

def snapshot():
    result = {'objects': {}, 'meshes': {}, 'actions': {}, 'materials': {}}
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
    for a in bpy.data.actions:
        bag = ac.channelbag(a)
        result['actions'][a.name] = [(c.data_path, c.array_index, c.extrapolation, [(freeze(k.co), freeze(k.handle_left), freeze(k.handle_right), k.interpolation, k.easing, k.handle_left_type, k.handle_right_type) for k in c.keyframe_points]) for c in bag.fcurves] if bag else []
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
    data = []
    for i in range(801):
        f = 1 + i * .125
        bpy.context.scene.frame_set(int(f), subframe=f % 1)
        bpy.context.view_layer.update()
        data.append({
            'frame': f,
            'bones': {b.name: freeze(b.matrix) for b in rig.pose.bones},
            'objects': {o.name: freeze(o.matrix_world) for o in bpy.data.objects if o.type == 'MESH'},
            'visible_kit': [n for n in ('Vanguard_Javelin_Throw', 'Vanguard_Javelin_Left_B', 'Vanguard_Javelin_Left_C') if not bpy.data.objects[n].hide_render]
        })
    return data

load(m['source_scene'], m['source_sha256'])
bpy.context.scene.frame_set(1)
baseline = snapshot()
source_poses = poses()
load(m['scene'], m['sha256'])
bpy.context.scene.frame_set(1)
candidate = snapshot()
assert not baseline['objects'][m['hidden_spare']]['hide_render']
assert candidate['objects'][m['hidden_spare']]['hide_render']
candidate['objects'][m['hidden_spare']]['hide_render'] = False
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
    'samples': len(candidate_poses), 'all_action_curves_exact': True,
    'all_mesh_uv_weights_materials_exact': True,
    'all_sampled_bone_and_object_matrices_exact': True,
    'hidden_spare_only': m['hidden_spare'], 'gates_passed': True,
    'rows': [{'frame': r['frame'], 'visible_javelins': r['visible_kit']} for r in candidate_poses],
    'scope': 'Visibility-only derivative. No new contact surfaces introduced; inherits R111 sampled contact/grip limits. Not native ammo handoff, reload animation, gameplay or author approval.'
}
(HERE / 'saved_checks.json').write_text(json.dumps(result, indent=2) + '\n')
print('## R112 saved data and801 poses exact; spare C hidden only', flush=True)
