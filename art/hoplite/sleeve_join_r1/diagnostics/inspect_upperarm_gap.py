"""Wider read-only close-ups of each upper arm: production, flat per-object colours, and arm mask off.

Nothing is saved. Usage: blender --background --factory-startup -t 2 SCENE.blend --python inspect_upperarm_gap.py -- TAG
"""
import bpy, json, sys
from pathlib import Path
from mathutils import Vector

H = Path(__file__).resolve().parent
tag = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'r16'
OUT = H / 'out' / ('upperarm_' + tag)
OUT.mkdir(parents=True, exist_ok=True)
scene = bpy.context.scene
scene.frame_set(1)
rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
pb = rig.pose.bones
W = rig.matrix_world
mid = {s: W @ ((pb['upperarm_' + s].head * .65 + pb['lowerarm_' + s].head * .35)) for s in 'lr'}
cam = scene.camera
scene.render.resolution_x = 560
scene.render.resolution_y = 560
scene.cycles.samples = 16
scene.render.threads_mode = 'FIXED'
scene.render.threads = 2
prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'OPTIX'
prefs.get_devices()
for d in prefs.devices:
    d.use = d.type == 'OPTIX'
scene.cycles.device = 'GPU'
for o in bpy.data.objects:
    if o.name.startswith('B3_Soil'):
        o.hide_render = True


def shoot(name, focus, offset, scale=.62):
    off = Vector(offset)
    cam.location = focus + off
    cam.rotation_euler = (-off).to_track_quat('-Z', 'Y').to_euler()
    cam.data.ortho_scale = scale
    scene.render.filepath = str(OUT / f'{name}.png')
    bpy.ops.render.render(write_still=True)


def views(s):
    out = 1 if s == 'l' else -1
    return {'front': (0, -4, .4), 'outer': (4 * out, -1, .6), 'top': (out * .8, -1.6, 4), 'back': (out * 1.2, 4, 1.5)}


def pass_(prefix):
    for s in 'lr':
        for name, off in views(s).items():
            shoot(f'{prefix}_{s}_{name}', mid[s], off)


pass_('prod')
# Arm skin mask off: shows whether the hole is masked skin or missing cloth.
arms = bpy.data.objects['Male_Peasant_Arms']
mask = [m for m in arms.modifiers if m.type == 'MASK']
for m in mask:
    m.show_render = False
for s in 'lr':
    shoot(f'nomask_{s}_front', mid[s], views(s)['front'])
    shoot(f'nomask_{s}_outer', mid[s], views(s)['outer'])
for m in mask:
    m.show_render = True
palette = {'Male_Peasant_Body': (0, 1, 1, 1), 'Male_Peasant_Arms': (1, .5, 0, 1), 'Byzantine_Padded_Sleeve_L': (0, 0, 1, 1), 'Byzantine_Padded_Sleeve_R': (0, 0, 1, 1), 'Byzantine_Quilted_Cuirass': (0, .8, 0, 1), 'Hoplite_Shoulder_Cover_L': (1, .8, 0, 1), 'Hoplite_Shoulder_Cover_R': (1, 0, 1, 1)}
for name, c in palette.items():
    o = bpy.data.objects[name]
    mat = bpy.data.materials.new('DIAG_' + name)
    mat.use_nodes = True
    b = mat.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = c
    b.inputs['Roughness'].default_value = .8
    for slot in o.material_slots:
        slot.material = mat
# Back faces red-tinted: an open hem looks different from a closed surface.
pass_('diag')
(OUT / 'legend.json').write_text(json.dumps(palette, indent=1))
print('UPPERARM_INSPECTION_DONE', flush=True)
