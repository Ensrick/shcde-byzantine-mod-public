"""Read-only close multi-angle review of both R3 weapons on their actual unit."""
import argparse
import ast
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
args = argparse.ArgumentParser()
args.add_argument('--source', type=Path)
args.add_argument('--out', type=Path, default=HERE / 'on_model_r3')
args.add_argument('--first', action='store_true')
opt = args.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
current = json.loads((HERE / 'CURRENT.json').read_text(encoding='utf-8'))
source = opt.source or Path(current['native_candidate'])
assert current['revision'] == 'R3'
def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda: f.read(4 * 1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()
assert sha(source) == current['native_candidate_sha256']
opt.out.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(source))
scene = bpy.context.scene
scene.frame_set(265)
bpy.context.view_layer.update()
tree = ast.parse((HERE / 'build_review_r2.py').read_text(encoding='utf-8'))
exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'data_signature'], type_ignores=[]), '<frozen geometry signature>', 'exec'))
mesh_signatures = {m.name: data_signature(m) for m in bpy.data.meshes}
action_signatures = {a.name: data_signature(a) for a in bpy.data.actions}
rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
pose = {p.name: [list(r) for r in p.matrix_basis] for p in rig.pose.bones}
rest = {b.name: [list(r) for r in b.matrix_local] for b in rig.data.bones}
transforms = {o.name: [list(r) for r in o.matrix_basis] for o in scene.objects if o.type != 'CAMERA'}
visibility = {o.name: o.hide_render for o in scene.objects}
kit = bpy.data.collections['IB_Spathion_R11_Proposed']
visible_gear = [o for o in kit.objects if o.type == 'MESH' and not o.hide_render]
assert any(o.name.startswith('Drawn_') for o in visible_gear)
assert any(o.name == 'Sheathed_Leather_over_wood_core' for o in visible_gear)
assert bpy.data.objects['IB_Spathion'].hide_render and bpy.data.objects['IB_Scabbard'].hide_render

# Use the established atlas palette approximation in temporary 3D materials.
# No tint, camera or other presentation edits are saved to the source scene.
mats = bpy.data.materials
rgb = np.array((.800, .109, .219))
srgb = (1 - .94) + .94 * rgb
factor = np.where(srgb > .04045, ((srgb + .055) / 1.055)**2.4, srgb / 12.92) * .374
for name in ('IB_Skirt_Solid_Team', 'IB_Banner_Team', 'IB_R41_Team_Wool'):
    mats[name].node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = tuple(.42 * factor) + (1,)
for name in ('IB_R35_Team_Lower_Sleeves', 'IB_R35_Team_Upper_Sleeves'):
    mats[name].node_tree.nodes[mats[name]['team_tint_node']].inputs[1].default_value = tuple(factor)
plume = mats['IB_Plume_Team_Horsehair']
nt = plume.node_tree
bs = nt.nodes['Principled BSDF']
tex = bs.inputs['Base Color'].links[0].from_node
tex.image = bpy.data.images[dict(plume['team_images'])['sample']]
dark = nt.nodes.new('ShaderNodeMix')
dark.data_type = 'RGBA'
dark.blend_type = 'MULTIPLY'
dark.inputs['Factor'].default_value = 1.
dark.inputs[7].default_value = (.374, .374, .374, 1)
nt.links.new(tex.outputs['Color'], dark.inputs[6])
nt.links.new(dark.outputs[2], bs.inputs['Base Color'])

scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 24
scene.render.threads_mode = 'FIXED'
scene.render.threads = 4
scene.render.resolution_x = 800
scene.render.resolution_y = 1050
scene.render.resolution_percentage = 100
camera = scene.camera
camera.data.type = 'ORTHO'
camera.data.lens = 50
gear_points = [o.matrix_world @ Vector(c) for o in visible_gear for c in o.bound_box]
zlow, zhigh = min(p.z for p in gear_points), max(p.z for p in gear_points)
upper = zhigh + .38
lower = zlow - .08
target = Vector((0, 0, (upper + lower) / 2))
scale = max(2.10, (upper - lower) * 1.08)
print('GEAR_FRAMING', [zlow, zhigh], list(target), scale, flush=True)
rendered = []
def render(name, label, az, point, height, el=12):
    path = opt.out / (name + '.png')
    assert not path.exists(), f'Refuse to overwrite {path}'
    a, e = math.radians(az), math.radians(el)
    point = Vector(point)
    camera.location = point + 12 * Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    camera.rotation_euler = (point - camera.location).to_track_quat('-Z', 'Y').to_euler()
    camera.data.ortho_scale = height
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    rendered.append(dict(file=path.name, label=label, azimuth_deg=az, elevation_deg=el, target_m=list(point), ortho_scale_m=height, sha256=sha(path)))
    print('EQUIPPED_VIEW', name, flush=True)
views = [('front', 'Front: sword and sheath', 0),
         ('sword_quarter', 'Sword side: three-quarter', -45),
         ('sword_profile', 'Sword side: profile', -90),
         ('sword_rear', 'Sword side: rear three-quarter', -135),
         ('back', 'Back: cloak and belt', 180),
         ('sheath_rear', 'Sheath side: rear three-quarter', 135),
         ('sheath_profile', 'Sheath side: profile', 90),
         ('sheath_quarter', 'Sheath side: three-quarter', 45)]
for name, label, az in (views[:1] if opt.first else views):
    render(name, label, az, target, scale)
if not opt.first:
    grip = bpy.data.objects['SPATHION_DRAWN__grip_origin'].matrix_world.translation
    mouth = bpy.data.objects['SPATHION_SHEATHED__mouth_grip_origin'].matrix_world @ Vector((0, 0, .096))
    render('sword_grip', 'Drawn sword: palm, guard and blade base', -40, grip + Vector((0, 0, -.025)), .72, 18)
    render('sheath_belt', 'Sheath: belt attachment and mouth', 105, mouth + Vector((0, 0, -.15)), .80, 18)

assert mesh_signatures == {m.name: data_signature(m) for m in bpy.data.meshes}
assert action_signatures == {a.name: data_signature(a) for a in bpy.data.actions}
assert pose == {p.name: [list(r) for r in p.matrix_basis] for p in rig.pose.bones}
assert rest == {b.name: [list(r) for r in b.matrix_local] for b in rig.data.bones}
assert transforms == {o.name: [list(r) for r in o.matrix_basis] for o in scene.objects if o.type != 'CAMERA'}
assert visibility == {o.name: o.hide_render for o in scene.objects}
assert sha(source) == current['native_candidate_sha256']
receipt = dict(state='PROPOSED: equipped static review, author approval pending',
    source_scene=source.name, source_sha256=current['native_candidate_sha256'],
    source_pointer='../CURRENT.json', frame=265, scene_saved=False,
    geometry_or_pose_changed=False, all_equipment_visibility_preserved=True,
    protected_meshes=len(mesh_signatures), protected_actions=len(action_signatures),
    protected_bones=len(pose), protected_non_camera_transforms=len(transforms),
    renderer='Cycles CPU24 samples; saved atlas scene lights',
    team_presentation=dict(team='red', mask_strength=.94, cloth_scale=.374),
    check_coverage='Read-only static R3 at frame265. Exact meshes/actions/bone rest and pose/gear transforms/visibility/source bytes; not whole-action contact or game acceptance.',
    views=rendered)
(opt.out / 'receipt.json').write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf-8')
print('EQUIPPED_REVIEW_PASS', len(rendered), len(mesh_signatures), len(action_signatures), len(pose), flush=True)
