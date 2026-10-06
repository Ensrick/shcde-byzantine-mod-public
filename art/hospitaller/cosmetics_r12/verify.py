"""Fresh-open preservation, option coverage and scoped held-shield checks."""
import ast
import hashlib
import json
import sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here))
import appearance
import gear
source, candidate, report = [Path(p).resolve() for p in sys.argv[sys.argv.index('--')+1:][:3]]
assert not report.exists()
helper = here.parent / 'mounted_barding_r9/verify.py'
module = ast.parse(helper.read_text())
definitions = [n for n in module.body if isinstance(n, (ast.Import, ast.ImportFrom, ast.FunctionDef))]
exec(compile(ast.Module(body=definitions, type_ignores=[]), str(helper), 'exec'), globals())
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()


def capture(path):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    for o in bpy.context.scene.objects:
        o.hide_viewport = False
        o.hide_set(False)
    bpy.context.view_layer.update()
    original = {o.name: hashlib.sha256(json.dumps((vertices(o), faces(o))).encode()).hexdigest()
                for o in bpy.context.scene.objects if o.type == 'MESH'}
    world = {o.name: np.array(o.matrix_world) for o in bpy.context.scene.objects if o.type == 'MESH'}
    rigs = {o.name: {b.name: [np.array(b.matrix), np.array(b.bone.matrix_local), np.array(b.scale)] for b in o.pose.bones}
            for o in bpy.context.scene.objects if o.type == 'ARMATURE'}
    visible = {o.name: evaluated(o) for o in bpy.context.scene.objects if o.type == 'MESH' and not o.hide_render}
    return original, world, rigs, visible


old, ow, rig, ov = capture(source)
new, nw, current_rig, nv = capture(candidate)
assert all(new[n] == h for n, h in old.items())
delta = max(float(abs(a - nw[n]).max()) for n, a in ow.items())
rig_delta = max(float(abs(a-b).max()) for n, bones in rig.items() for name, values in bones.items()
                for a, b in zip(values, current_rig[n][name]))
assert delta < 1e-6 and rig_delta == 0
scene = bpy.context.scene
bank = json.loads(scene['r12_bank'])
replaced = set(bank['copies']) | {'Helmet', 'Crusader R5 | five ventral neck clasps'}
unrelated = {n: data for n, data in ov.items() if n not in replaced}
unrelated_drift = max(max((a-b).length for a,b in zip(p,nv[n][0])) for n,(p,f) in unrelated.items())
assert unrelated_drift == 0
copy_drift = {}
for name, new_name in bank['copies'].items():
    p, f = ov[name]
    q, g = nv[new_name]
    assert f == g and len(p) == len(q)
    copy_drift[new_name] = max((a-b).length for a,b in zip(p,q))
assert max(copy_drift.values()) == 0
assert not any(im.source == 'FILE' and not im.packed_file for im in bpy.data.images)
cfg = json.loads((here / 'catalog.json').read_text())
option_checks = []
for cross in cfg['crosses']:
    for pattern in cfg['patterns']:
        for shape in cfg['shield_shapes']:
            for finish in cfg['metal_finishes']:
                for ornaments in cfg['neck_ornaments']:
                    appearance.select(scene, cross, pattern, shape, finish, ornaments)
                    visible = [k for k,n in bank['shields'].items() if not bpy.data.objects[n].hide_render]
                    assert visible == [shape]
                    assert all(bpy.data.objects[n].hide_render == (not ornaments) for n in bank['ornaments'])
                    assert all(bpy.data.objects[n].data.materials[0].name == bank['fitting_finish'][finish] for n in bank['clasps'])
                    option_checks.append((cross, pattern, shape, finish, ornaments))
assert len(option_checks) == 108
appearance.select(scene, 'hospitaller', 'white_on_team')
body = bpy.data.objects[bank['copies']['Hospitaller R11 | rider body']]
hand_groups = {g.index for g in body.vertex_groups if 'LeftHand' in g.name or ('Left' in g.name and 'Finger' in g.name)}
hand_ids = {v.index for v in body.data.vertices if any(g.group in hand_groups and g.weight > .01 for g in v.groups)}
points, triangles = evaluated(body)
hand_triangles = [t for t in triangles if set(t) <= hand_ids]
assert hand_ids and hand_triangles
hand = tree((points, hand_triangles))
shield_contacts = {}
for shape, name in bank['shields'].items():
    obj = bpy.data.objects[name]
    obj.hide_viewport = False
    bpy.context.view_layer.update()
    mesh_points, mesh_triangles = evaluated(obj)
    full_shield = tree((mesh_points, mesh_triangles))
    board_ids = set(max(gear.components(obj.data), key=len))
    board_triangles = [t for t in mesh_triangles if set(t) <= board_ids]
    assert len(board_ids) >= 60 and board_triangles
    board = tree((mesh_points, board_triangles))
    shield_contacts[shape] = {'left_hand_board_crossings': len(hand.overlap(board)),
                              'left_hand_full_shield_crossings_including_handle': len(hand.overlap(full_shield)),
                              'left_hand_vertices': len(hand_ids), 'left_hand_triangles': len(hand_triangles),
                              'shield_vertices': len(mesh_points), 'shield_triangles': len(mesh_triangles),
                              'board_vertices': len(board_ids), 'board_triangles': len(board_triangles)}
assert all(shield_contacts[shape]['left_hand_board_crossings'] == 0 for shape in ('heater', 'cataphract_kite_no_boss'))
prints = {}
receipt = json.loads((candidate.parent / 'build_receipt.json').read_text())
kit = combined(['Naminoff_Gear_01', 'Crusader R6 | layered saddle underside', 'Crusader R9 | quarter-turned stirrup irons'])
previous = json.loads((here.parent / 'mounted_barding_r10/settings.json').read_text())
for cross in cfg['crosses']:
    appearance.select(scene, cross, 'white_on_team')
    probes = {}
    for spec in previous['panels']:
        old_name = 'Crusader R11 | ' + ('front' if 'front' in spec['candidate'] else 'rear') + ' dark cloth equal print'
        obj = bpy.data.objects[bank['copies'][old_name]]
        original_data = obj.data
        obj.data = original_data.copy()
        ratio = receipt['glyph_spans'][cross] / .9328125
        for uv in obj.data.uv_layers['Emblem UV'].data:
            uv.uv = (.5 + (uv.uv.x-.5)*ratio, .5 + (uv.uv.y-.5)*ratio)
        params = dict(spec, center_z_m=previous['center_z_m'], emblem_size_m=.36/receipt['glyph_spans'][cross])
        probes[obj.name] = emblem_probe(obj, params, kit)
        temporary = obj.data
        obj.data = original_data
        bpy.data.meshes.remove(temporary)
    prints[cross] = probes
print_pass = all(p['missing_surface_samples'] == 0 and p['kit_occluded_samples'] == 0 and p['maximum_projection_error_m'] < 1e-6
                 for panels in prints.values() for sides in panels.values() for p in sides.values())
result = {'state': 'PROPOSED', 'source_sha256': sha(source), 'candidate_sha256': sha(candidate),
          'source_meshes_exact': len(old), 'source_world_delta_m': delta, 'rig_delta': rig_delta,
          'unrelated_visible_objects': len(unrelated), 'unrelated_evaluated_drift_m': unrelated_drift,
          'copied_evaluated_drift_m': copy_drift, 'choice_combinations_checked': len(option_checks),
          'unpacked_file_images': 0, 'shield_hand_contacts': shield_contacts, 'sampled_prints': prints,
          'sampled_prints_pass': print_pass,
          'limits': 'Static preservation/selection and scoped hand/surface probes, not all-prop/body contact, anatomy, riding motion or sprite/runtime acceptance'}
report.write_text(json.dumps(result, indent=2))
print(json.dumps({k: v for k,v in result.items() if k != 'sampled_prints'}), flush=True)
assert print_pass
