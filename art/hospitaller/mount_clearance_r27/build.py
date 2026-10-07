"""Bounded mounting fitting with original saddle palms and standing belt angle."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys
sys.dont_write_bytecode = True
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'mounted_posture_r14'))
import fit

p = argparse.ArgumentParser()
p.add_argument('--scene', type=Path, required=True)
p.add_argument('--controls', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
assert sha(a.scene) == '173ec8c00309fc928b9ccf2a28d336b61296a49eace1d151d5803850d1863ee6'
controls = json.loads(a.controls.read_text())

def curve(name, frame):
    keys = controls[name]
    for (lo, x), (hi, y) in zip(keys, keys[1:]):
        if lo <= frame <= hi:
            t = (frame - lo) / (hi - lo)
            return x + (y - x) * t * t * (3 - 2 * t)
    return keys[0][1] if frame < keys[0][0] else keys[-1][1]

bpy.ops.wm.open_mainfile(filepath=str(a.scene))
scene = bpy.context.scene
rig = bpy.data.objects['Templar']
source_action = rig.animation_data.action
source_action.use_fake_user = True
carrier = bpy.data.objects['R21 | sheathed longsword carrier']
scene.frame_set(144)
fit.update()
relative = fit.world(rig, rig.pose.bones['mixamorig:Hips']).inverted() @ carrier.matrix_world
final_height = fit.position(rig, rig.pose.bones['mixamorig:Hips']).z
bank = json.loads(scene['r12_bank'])
garments = [bpy.data.objects[bank['copies']['Hospitaller R11 | ' + role]] for role in ('shoulder mantle', 'back cape')]
shields = [o for o in scene.objects if o.name.startswith('R21 transfer | ')
           and not any(word in o.name.lower() for word in ('lance', 'pennon', 'pennant', 'swallowtail'))]
for o in scene.objects:
    if o.type == 'MESH':
        o.hide_viewport = True
        o.hide_set(True)
source = {}
for frame in range(1, 145):
    scene.frame_set(frame)
    fit.update()
    source[frame] = {b.name: b.matrix_basis.copy() for b in rig.pose.bones}
rows = []
poses = []
cloth = {o.name: [] for o in garments}
held_shields = {o.name: [] for o in shields}
pickup_delta = None
shift = Vector(controls['shield_pickup_shift_m'])
for frame in range(1, 145):
    rig.animation_data.action = source_action
    scene.frame_set(frame)
    for name, matrix in source[frame].items():
        rig.pose.bones[name].matrix_basis = matrix
    fit.update()
    bones = {b.name: fit.world(rig, b).copy() for b in rig.pose.bones}
    old_shields = {o.name: o.matrix_world.copy() for o in shields}
    hip = rig.pose.bones['mixamorig:Hips']
    amount = curve('hip_correction', frame)
    reach_amount = curve('shield_reach', frame)
    if amount or reach_amount:
        target = bones[hip.name].copy()
        target.translation.x *= 1 - amount
        target.translation.z += amount * (final_height - target.translation.z)
        lean = -math.atan2(target.translation.x - bones[hip.name].translation.x, .48)
        target.translation += shift * reach_amount
        hip.matrix = rig.matrix_world.inverted() @ target
        fit.update()
        for part, portion in (('Spine', .55), ('Spine1', .30), ('Spine2', .15)):
            bone = rig.pose.bones['mixamorig:' + part]
            fit.set_rotation(rig, bone, Quaternion((0, 1, 0), lean * portion) @ fit.world(rig, bone).to_quaternion())
        fit.set_rotation(rig, rig.pose.bones['mixamorig:Head'], bones['mixamorig:Head'].to_quaternion())
    observations = {}
    for side in ('Left', 'Right'):
        for kind, distal, lower in (('leg', 'Foot', 'Leg'), ('arm', 'Hand', 'ForeArm')):
            elbow = curve('elbow', frame) if side == 'Left' and kind == 'arm' else 0
            reach = reach_amount if kind == 'arm' else 0
            if amount == 0 and elbow == 0 and reach_amount == 0:
                continue
            old = bones['mixamorig:' + side + distal]
            target = old.translation + shift * reach
            guide = bones['mixamorig:' + side + lower].translation + shift * reach
            if elbow:
                shoulder = fit.position(rig, rig.pose.bones['mixamorig:LeftArm'])
                guide = shoulder + Quaternion((target - shoulder).normalized(), math.radians(elbow)) @ (guide - shoulder)
            try:
                observations[side + kind] = fit.limb(rig, side, kind, target, guide, foot_q=old.to_quaternion())
            except AssertionError as exc:
                upper_name = 'Arm' if kind == 'arm' else 'UpLeg'
                shoulder = fit.position(rig, rig.pose.bones['mixamorig:' + side + upper_name])
                segments = [rig.pose.bones['mixamorig:' + side + part] for part in (upper_name, lower)]
                lengths = [(fit.position(rig, b, True) - fit.position(rig, b)).length for b in segments]
                print('REACH_FAILURE', json.dumps(dict(frame=frame, side=side, kind=kind, shoulder=list(shoulder), target=list(target),
                                                       source_target=list(old.translation), shift=list(shift * reach),
                                                       distance=(target-shoulder).length, lengths=lengths)), flush=True)
                raise AssertionError((frame, side, kind, 'Native-length contact infeasible')) from exc
    delta = fit.world(rig, rig.pose.bones['mixamorig:Spine2']) @ bones['mixamorig:Spine2'].inverted()
    for o in garments:
        assert len(o.data.shape_keys.key_blocks) == 145
        co = np.array([v.co[:] for v in o.data.shape_keys.key_blocks[frame].data])
        cloth[o.name].append((np.array(delta) @ np.column_stack((co, np.ones(len(co)))).T).T[:, :3].astype(np.float32))
    mount = relative.copy()
    mount.translation.x += curve('outward_m', frame) / fit.world(rig, hip).to_scale().x
    world_carrier = fit.world(rig, hip) @ mount
    poses.append((frame, {b.name: b.matrix_basis.copy() for b in rig.pose.bones}, world_carrier.copy()))
    shield_delta = fit.world(rig, rig.pose.bones['mixamorig:LeftForeArm']) @ bones['mixamorig:LeftForeArm'].inverted()
    if frame == 101:
        pickup_delta = shield_delta.copy()
    for o in shields:
        held_shields[o.name].append((shield_delta @ old_shields[o.name]) if frame > 101 else old_shields[o.name])
    rows.append(dict(frame=frame, hip_correction=amount, elbow_degrees=curve('elbow', frame),
                     outward_m=curve('outward_m', frame), shield_reach=curve('shield_reach', frame), limbs=observations))
    if frame % 24 == 0:
        print('FIT', frame, flush=True)
assert pickup_delta is not None
for values in held_shields.values():
    for frame in range(101):
        values[frame] = pickup_delta @ values[frame]
action = source_action.copy()
action.name = 'R27 | Mounting clearance candidate'
rig.animation_data.action = action
carrier.rotation_mode = 'QUATERNION'
if carrier.animation_data and carrier.animation_data.action:
    carrier.animation_data.action.use_fake_user = True
    carrier.animation_data.action = carrier.animation_data.action.copy()
for o in shields:
    o.animation_data.action.use_fake_user = True
    o.animation_data.action = o.animation_data.action.copy()
    o.animation_data.action.name = 'R27 | Shield pickup | ' + o.name
previous = {}
for frame, pose, world_carrier in poses:
    scene.frame_set(frame)
    for name, matrix in pose.items():
        b = rig.pose.bones[name]
        b.matrix_basis = matrix
        if name in previous and b.rotation_quaternion.dot(previous[name]) < 0:
            b.rotation_quaternion = -b.rotation_quaternion
        previous[name] = b.rotation_quaternion.copy()
        b.keyframe_insert('location', frame=frame)
        b.keyframe_insert('rotation_quaternion', frame=frame)
    fit.update()
    for _ in range(2):
        carrier.matrix_world = world_carrier
        fit.update()
    for o in [carrier, *shields]:
        if o in shields:
            o.matrix_world = held_shields[o.name][frame - 1]
        if o.name in previous and o.rotation_quaternion.dot(previous[o.name]) < 0:
            o.rotation_quaternion = -o.rotation_quaternion
        previous[o.name] = o.rotation_quaternion.copy()
        o.keyframe_insert('location', frame=frame)
        o.keyframe_insert('rotation_quaternion', frame=frame)
for o in garments:
    for frame, co in enumerate(cloth[o.name], 1):
        o.data.shape_keys.key_blocks[frame].data.foreach_set('co', co.ravel())
for act in (action, carrier.animation_data.action, *(o.animation_data.action for o in shields)):
    for layer in act.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    for key in fc.keyframe_points:
                        key.interpolation = 'LINEAR'
for o in scene.objects:
    o.hide_viewport = False
    o.hide_set(False)
scene.frame_set(1)
fit.update()
scene['r27_motion'] = json.dumps(dict(state='PROPOSED', scope='Mounting clearance; pending cloth and author review', source_sha256=sha(a.scene)))
a.out.mkdir(parents=True, exist_ok=False)
candidate = a.out / 'crusader_mount_clearance_r27.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(candidate))
(a.out / 'build.json').write_text(json.dumps(dict(state='PROPOSED', source_sha256=sha(a.scene), candidate_sha256=sha(candidate),
                                               controls=controls, samples=rows, shield_pickup_delta=[list(r) for r in pickup_delta]), indent=2))
