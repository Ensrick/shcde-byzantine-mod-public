"""Render an upper arm from outside along specific coverage-check ray directions (same basis as check_coverage).

Usage: blender -b SCENE --python THIS -- OUTDIR SIDE T ANGLE [ANGLE ...]
Ground/soil hidden; production pass, then flat per-object colours.
"""
import bpy, sys, math
from pathlib import Path
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:]
out = Path(argv[0]); out.mkdir(parents=True, exist_ok=True)
s = argv[1]; ti = float(argv[2]); angles = [int(x) for x in argv[3:] if x != 'noshield']
HIDE_SHIELD = 'noshield' in argv
scene = bpy.context.scene
rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
for o in bpy.data.objects:
    if o.name.startswith(('B3_Soil', 'R13_Review_Ground', 'R9_Review_Ground')) or (HIDE_SHIELD and o.name == 'Byzantine_Left_Forearm_Shield'):
        o.hide_render = True
scene.render.resolution_x = scene.render.resolution_y = 420
scene.cycles.samples = 16
scene.render.threads_mode = 'FIXED'; scene.render.threads = 2
prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'OPTIX'; prefs.get_devices()
for d in prefs.devices:
    d.use = d.type == 'OPTIX'
scene.cycles.device = 'GPU'
pb = rig.pose.bones; W = rig.matrix_world
sh = W @ pb['upperarm_' + s].head; el = W @ pb['lowerarm_' + s].head
ax = (el - sh).normalized(); L = (el - sh).length
ref = Vector((0, 0, 1)) if abs(ax.z) < .9 else Vector((1, 0, 0))
p1 = (ref - ax * ref.dot(ax)).normalized(); p2 = ax.cross(p1)
c = sh + ax * L * ti
cam = scene.camera


def shoot(tag):
    for a in angles:
        ang = a * math.pi / 12
        d = p1 * math.cos(ang) + p2 * math.sin(ang)
        off = d * 2.5
        cam.location = c + off
        cam.rotation_euler = (-off).to_track_quat('-Z', 'Y').to_euler()
        cam.data.ortho_scale = .30
        scene.render.filepath = str(out / f'{tag}_{s}_a{a:02d}.png')
        bpy.ops.render.render(write_still=True)


shoot('prod')
pal = {'Male_Peasant_Body': (0, 1, 1, 1), 'Male_Peasant_Arms': (1, .45, 0, 1), 'Byzantine_Padded_Sleeve_L': (0, 0, 1, 1), 'Byzantine_Padded_Sleeve_R': (0, 0, 1, 1), 'Byzantine_Quilted_Cuirass': (0, .7, 0, 1), 'Hoplite_Shoulder_Cover_L': (1, 0, 1, 1), 'Hoplite_Shoulder_Cover_R': (1, 0, 1, 1)}
for o in bpy.data.objects:
    if o.type != 'MESH':
        continue
    col = pal.get(o.name, (.35, .35, .35, 1))
    m = bpy.data.materials.new('RAYDIAG_' + o.name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = col; b.inputs['Roughness'].default_value = .9
    for slot in o.material_slots:
        slot.material = m
shoot('diag')
print('RAY_VIEWS_DONE', flush=True)
