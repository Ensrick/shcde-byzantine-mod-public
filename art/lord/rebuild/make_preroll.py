"""Add a cloth pre-roll to a rebuilt-Lord action scene (Claude, 2026-10-05).

blender -b <action scene.blend> --python make_preroll.py -- <out.blend> [blend_frames=40] [hold=20] [start_pose.json]
Shifts the rig and mace actions by blend+hold frames, keys the start pose at frame 0 (the rest
pose, or frame 0 of a transfer_motion.py motion json, e.g. the R43 A-pose the cape was draped in), eases
to the action's first pose by frame <blend>, holds to the original start, then plays the
action. Cloth then settles on the clean rest pose (where the R43 cape fits) and is carried
into the stance instead of starting tangled in the arms. Saves a new file; the input is
not modified.
"""
import bpy, sys
from pathlib import Path
from mathutils import Matrix
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools'))
import anim_cookbook as ac
A = sys.argv[sys.argv.index('--') + 1:]
out = Path(A[0]); blend = int(A[1]) if len(A) > 1 else 40; hold = int(A[2]) if len(A) > 2 else 20; shift = blend + hold
import json
start_pose = json.loads(Path(A[3]).read_text())['frames'][0]['pose'] if len(A) > 3 else None
sc = bpy.context.scene; rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']; mace = bpy.data.objects.get('Lord_Drawn_Spathion')
start, end = sc.frame_start, sc.frame_end
for ob in [o for o in (rig, mace) if o and o.animation_data and o.animation_data.action]:
    for fc in ac.channelbag(ob.animation_data.action).fcurves:
        for k in fc.keyframe_points:
            k.co.x += shift; k.handle_left.x += shift; k.handle_right.x += shift
sc.frame_set(start + shift); bpy.context.view_layer.update()
first = {pb.name: pb.matrix_basis.copy() for pb in rig.pose.bones}
for pb in rig.pose.bones:
    rot = 'rotation_quaternion' if pb.rotation_mode == 'QUATERNION' else 'rotation_euler'
    pb.matrix_basis = Matrix([list(r) for r in start_pose[pb.name]]) if start_pose and pb.name in start_pose else Matrix.Identity(4)
    for p in ('location', rot, 'scale'): pb.keyframe_insert(p, frame=start)
    pb.matrix_basis = first[pb.name]
    for p in ('location', rot, 'scale'): pb.keyframe_insert(p, frame=start + blend)
for fc in ac.channelbag(rig.animation_data.action).fcurves:
    for k in fc.keyframe_points: k.interpolation = 'LINEAR'
sc.frame_start, sc.frame_end = start, end + shift
sc['lord_preroll_frames'] = shift
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
print('## preroll', shift, 'frames; action now', sc.frame_start, '-', sc.frame_end, flush=True)
