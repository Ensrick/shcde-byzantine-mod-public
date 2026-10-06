"""Read-only close-ups of both upper arms in a stored action frame (or rest), production materials.

Usage: blender -b SCENE --python render_arm_poses.py -- OUTDIR TAG ACTION|rest FRAME
"""
import bpy, sys
from pathlib import Path
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:]
out = Path(argv[0]); out.mkdir(parents=True, exist_ok=True)
tag, act, frame = argv[1], argv[2], int(argv[3])
scene = bpy.context.scene
rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
rig.animation_data_create()
rig.animation_data.action = None if act == 'rest' else bpy.data.actions[act]
scene.frame_set(frame)
cam = scene.camera
if cam is None:
    cd = bpy.data.cameras.new('ReviewCam'); cam = bpy.data.objects.new('ReviewCam', cd); scene.collection.objects.link(cam); scene.camera = cam
cam.data.type = 'ORTHO'
scene.render.engine = 'CYCLES'
scene.render.resolution_x = scene.render.resolution_y = 420
scene.render.film_transparent = True
scene.cycles.samples = 16
scene.render.threads_mode = 'FIXED'; scene.render.threads = 2
prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'OPTIX'; prefs.get_devices()
for d in prefs.devices:
    d.use = d.type == 'OPTIX'
scene.cycles.device = 'GPU'
pb = rig.pose.bones
W = rig.matrix_world
for s in 'lr':
    focus = W @ (pb['upperarm_' + s].head * .35 + pb['lowerarm_' + s].head * .65)
    out_dir = 1 if s == 'l' else -1
    for name, off in [('front', (0, -3, .3)), ('outer', (3 * out_dir, 0, .3)), ('back', (0, 3, .3))]:
        o = Vector(off)
        cam.location = focus + o
        cam.rotation_euler = (-o).to_track_quat('-Z', 'Y').to_euler()
        cam.data.ortho_scale = .38
        scene.render.filepath = str(out / f'{tag}_{s}_{name}.png')
        bpy.ops.render.render(write_still=True)
print('ARM_POSES_DONE', flush=True)
