"""Fit a rim pickup to the supported board, then recover the original held pose."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys
sys.dont_write_bytecode = True
import bpy
from mathutils import Matrix, Quaternion, Vector
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'mounted_posture_r14'))
import fit

p = argparse.ArgumentParser()
p.add_argument('--scene', type=Path, required=True)
p.add_argument('--calibration', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
bpy.ops.wm.open_mainfile(filepath=str(a.scene))
scene = bpy.context.scene
assert json.loads(scene['r28_storage'])['pickup'] == 'Not yet adapted'
rig = bpy.data.objects['Templar']
action = rig.animation_data.action
action.use_fake_user = True
body = bpy.data.objects['R21 | transfer body and dependent drape']
board = bpy.data.objects['R21 transfer | R20 | enlarged mounted cataphract_kite_no_boss']
hand = rig.pose.bones['mixamorig:LeftHand']
calibration = json.loads(a.calibration.read_text())['palms']['Left']
pad = Vector(calibration['center'])
assert calibration['region_vertices'] == 134 and len(calibration['pad_faces']) == 20
for o in scene.objects:
    o.hide_viewport = False
    o.hide_set(False)

def smooth(t):
    t = min(1, max(0, t))
    return t * t * (3 - 2 * t)

source = {}
for frame in range(1, 145):
    scene.frame_set(frame)
    fit.update()
    source[frame] = dict(pose={b.name: b.matrix_basis.copy() for b in rig.pose.bones},
        hand=fit.world(rig, hand).copy(), elbow=fit.position(rig, rig.pose.bones['mixamorig:LeftForeArm']).copy(),
        upper=fit.position(rig, rig.pose.bones['mixamorig:LeftArm']).copy(),
        shield=board.matrix_world.copy())
flat_q = source[83]['hand'].to_quaternion()
scene.frame_set(96)
fit.update()
points, faces = fit.evaluated(board)
top = max(v.z for v in points)
selected = [v for v in points if v.z > top - .04 and abs(v.y + .65) < .12]
assert selected, 'No evaluated upper rim selection'
rim = Vector(((min(v.x for v in selected) + max(v.x for v in selected)) / 2,
              -.65, max(v.z for v in selected)))
rim_local = source[96]['shield'].inverted() @ rim
initial_relative_q = source[96]['shield'].to_quaternion().inverted() @ flat_q
last_palm = source[111]['hand'] @ pad
held_local = source[111]['shield'].inverted() @ last_palm
rows, poses = [], []
last_guide_angle = None
for frame in range(1, 145):
    scene.frame_set(frame)
    for name, matrix in source[frame]['pose'].items():
        rig.pose.bones[name].matrix_basis = matrix
    fit.update()
    record = dict(frame=frame, changed=False)
    if 83 < frame < 111:
        take = smooth((frame - 83) / 13)
        transfer = smooth((frame - 101) / 10)
        board_matrix = source[frame]['shield']
        native_palm = source[frame]['hand'] @ pad
        native_contact_local = board_matrix.inverted() @ native_palm
        contact_local = rim_local.lerp(native_contact_local, transfer)
        contact = board_matrix @ contact_local
        q = (board_matrix.to_quaternion() @ initial_relative_q).slerp(source[frame]['hand'].to_quaternion(), transfer)
        wrist = contact - q @ (pad * source[frame]['hand'].to_scale().x)
        original = source[frame]['hand']
        target = original.translation.lerp(wrist, take)
        orientation = original.to_quaternion().slerp(q, take)
        shoulder = fit.position(rig, rig.pose.bones['mixamorig:LeftArm'])
        # Angular bend-plane interpolation cannot pass through a zero-length pole.
        native_upper = source[frame]['elbow'] - source[frame]['upper']
        native_lower = source[frame]['hand'].translation - source[frame]['elbow']
        native_hinge = native_upper.cross(native_lower).normalized()
        axis = (target - shoulder).normalized()
        native_pole = axis.cross(native_hinge)
        assert native_pole.length > .01, (frame, 'Native bend plane degeneracy')
        native_pole.normalize()
        outward = Vector((.22, target.y + .06 - shoulder.y, (target.z - shoulder.z) / 2))
        outward -= axis * outward.dot(axis)
        assert outward.length > .01, (frame, 'Outside guide degeneracy')
        outward.normalize()
        angle = math.atan2(axis.dot(native_pole.cross(outward)), native_pole.dot(outward))
        if last_guide_angle is not None:
            while angle-last_guide_angle > math.pi:
                angle -= 2*math.pi
            while angle-last_guide_angle < -math.pi:
                angle += 2*math.pi
        last_guide_angle = angle
        pole = Quaternion(axis, angle*take*(1-transfer)) @ native_pole
        guide = shoulder + pole*.20
        try:
            result = fit.limb(rig, 'Left', 'arm', target, guide, foot_q=orientation)
        except AssertionError as exc:
            print('REACH_FAILURE', frame, list(shoulder), list(target), (target-shoulder).length, flush=True)
            raise AssertionError((frame, 'Supported shield pickup requires infeasible native reach')) from exc
        actual_palm = fit.world(rig, hand) @ pad
        record.update(changed=True, approach=take, transfer=transfer,
                      guide_angle_degrees=math.degrees(angle), native_hinge=list(native_hinge),
                      contact=list(contact), palm=list(actual_palm),
                      contact_error_m=(actual_palm-contact).length if take == 1 else None, limb=result)
    rows.append(record)
    poses.append({b.name: b.matrix_basis.copy() for b in rig.pose.bones})
new_action = action.copy()
new_action.name = 'R28 | Mount | Supported shield pickup'
rig.animation_data.action = new_action
previous = {}
for frame, pose in enumerate(poses, 1):
    scene.frame_set(frame)
    for part in ('Arm', 'ForeArm', 'Hand'):
        b = rig.pose.bones['mixamorig:Left' + part]
        b.matrix_basis = pose[b.name]
        if b.name in previous and b.rotation_quaternion.dot(previous[b.name]) < 0:
            b.rotation_quaternion = -b.rotation_quaternion
        previous[b.name] = b.rotation_quaternion.copy()
        b.keyframe_insert('rotation_quaternion', frame=frame)
for layer in new_action.layers:
    for strip in layer.strips:
        for bag in strip.channelbags:
            for fc in bag.fcurves:
                for key in fc.keyframe_points:
                    key.interpolation = 'LINEAR'
scene.frame_set(1)
fit.update()
scene['r28_storage'] = json.dumps(dict(state='PROPOSED', support='Horse-relative evaluated flank',
    pickup='Upper rim, then continuous transfer to original held grip; author review pending'))
a.out.mkdir(parents=True, exist_ok=False)
candidate = a.out / 'crusader_supported_shield_mount_r28.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(candidate))
(a.out / 'pickup.json').write_text(json.dumps(dict(source_sha256=sha(a.scene), candidate_sha256=sha(candidate),
    calibration_sha256=sha(a.calibration), selected_rim_vertices=len(selected), rim_world=list(rim),
    rim_local=list(rim_local), held_local=list(held_local), palm_calibration=calibration,
    changed_bones=['mixamorig:Left' + part for part in ('Arm', 'ForeArm', 'Hand')],
    changed_frames=[84,110], samples=rows,
    limitations=['Rim-to-held support is authored kinematics, not strap dynamics',
                 'Inherited frozen mantle/cape and existing contacts are not corrected',
                 'No universal anatomical range certificate or game timing approval']), indent=2))
print('PICKUP', candidate, flush=True)
