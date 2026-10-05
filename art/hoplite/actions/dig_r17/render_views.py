"""Render the R16-standard review cameras (front/right/oblique/full) of a saved dig still. Read-only.

Usage: blender -b SCENE --python THIS -- OUTDIR PREFIX
Camera placement copies dig_elbow_r16/render_still.py so before/after frames line up.
"""
import bpy, sys
from pathlib import Path
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:]
out = Path(argv[0]); out.mkdir(parents=True, exist_ok=True)
prefix = argv[1]
scene = bpy.context.scene
scene.frame_set(1)
rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
for o in bpy.data.objects:
    if o.name.startswith('B3_Soil'):
        o.hide_render = True
cam = scene.camera
scene.render.resolution_x = scene.render.resolution_y = 640
scene.render.resolution_percentage = 100
scene.cycles.samples = 24
scene.render.threads_mode = 'FIXED'; scene.render.threads = 2
prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'OPTIX'; prefs.get_devices()
for d in prefs.devices:
    d.use = d.type == 'OPTIX'
scene.cycles.device = 'GPU'
neck = rig.pose.bones['neck_01'].head
focus = (rig.pose.bones['hand_r'].head + neck) / 2
if len(argv) > 2 and argv[2] == 'fixed-focus':
    focus = Vector([float(x) for x in argv[3:6]])
for name, offset in [('front', (0, -4, .5)), ('right', (-4, 0, .5)), ('oblique', (-2, -4, 1.1))]:
    off = Vector(offset); cam.location = focus + off
    cam.rotation_euler = (-off).to_track_quat('-Z', 'Y').to_euler(); cam.data.ortho_scale = 1.12
    scene.render.filepath = str(out / f'{prefix}_{name}.png'); bpy.ops.render.render(write_still=True)
off = Vector((-2.8, -4, 1.5)); cam.location = Vector((-.15, -.25, .72)) + off
cam.rotation_euler = (-off).to_track_quat('-Z', 'Y').to_euler(); cam.data.ortho_scale = 2.05
scene.render.filepath = str(out / f'{prefix}_full.png'); bpy.ops.render.render(write_still=True)
print('VIEWS_DONE', list(focus), flush=True)
