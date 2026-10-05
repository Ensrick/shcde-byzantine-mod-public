"""Read-only close-ups framed on each posed upper arm, perpendicular to its axis.

Passes: production; per-material flat colours (tunic linen vs shirt, sleeve, skin);
skin mask off with garments hidden. Usage: blender -b SCENE --python THIS -- TAG
"""
import bpy, json, sys, math
from pathlib import Path
from mathutils import Vector

H = Path(__file__).resolve().parent
tag = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'scene'
OUT = H / 'out' / ('armaxis_' + tag)
OUT.mkdir(parents=True, exist_ok=True)
scene = bpy.context.scene
scene.frame_set(1)
rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
pb = rig.pose.bones
W = rig.matrix_world
scene.render.resolution_x = 480
scene.render.resolution_y = 480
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
    if o.name.startswith('B3_Soil') or o.name == 'Byzantine_Left_Forearm_Shield':
        o.hide_render = True
cam = scene.camera


def frames(s):
    sh = W @ pb['upperarm_' + s].head
    el = W @ pb['lowerarm_' + s].head
    ax = (el - sh).normalized()
    focus = sh * .35 + el * .65
    up = Vector((0, 0, 1))
    p1 = (up - ax * up.dot(ax)).normalized()
    p2 = ax.cross(p1).normalized()
    return focus, {'above': p1, 'side_a': p2, 'side_b': -p2, 'below': -p1}


def shoot(name, focus, direction, scale=.34):
    off = direction * 3
    cam.location = focus + off
    cam.rotation_euler = (-off).to_track_quat('-Z', 'Y').to_euler()
    cam.data.ortho_scale = scale
    scene.render.filepath = str(OUT / f'{name}.png')
    bpy.ops.render.render(write_still=True)


def run(prefix):
    for s in 'lr':
        focus, dirs = frames(s)
        for n, d in dirs.items():
            shoot(f'{prefix}_{s}_{n}', focus, d)


run('prod')
# Flat colours by material role.
role = {}


def flat(name, rgba):
    m = bpy.data.materials.new('DIAGF_' + name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = rgba
    b.inputs['Roughness'].default_value = .9
    return m


colours = {}
for o in bpy.data.objects:
    if o.type != 'MESH' or o.hide_render:
        continue
    for slot in o.material_slots:
        if not slot.material:
            continue
        key = o.name + ':' + slot.material.name
        if o.name.startswith('Byzantine_Padded_Sleeve'):
            c = (0, 0, 1, 1)
        elif o.name == 'Male_Peasant_Body' and 'Linen' in slot.material.name:
            c = (0, 1, 1, 1)
        elif o.name == 'Male_Peasant_Body':
            c = (1, 1, 1, 1)
        elif o.name == 'Male_Peasant_Arms':
            c = (1, .45, 0, 1)
        elif o.name.startswith('Hoplite_Shoulder_Cover'):
            c = (1, 0, 1, 1)
        elif o.name == 'Byzantine_Quilted_Cuirass':
            c = (0, .7, 0, 1)
        else:
            c = (.35, .35, .35, 1)
        colours[key] = c
        slot.material = flat(key, c)
run('diag')
arms = bpy.data.objects['Male_Peasant_Arms']
for m in arms.modifiers:
    if m.type == 'MASK':
        m.show_render = False
        m.show_viewport = False
for n in ['Byzantine_Padded_Sleeve_L', 'Byzantine_Padded_Sleeve_R']:
    bpy.data.objects[n].hide_render = True
run('skin')
(OUT / 'legend.json').write_text(json.dumps(colours, indent=1))
print('ARMAXIS_DONE', flush=True)
