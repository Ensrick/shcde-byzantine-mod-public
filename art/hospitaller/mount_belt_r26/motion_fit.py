"""Separate belt-suspension/clearance trial; retain native palm and foot targets."""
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
p.add_argument('--out', type=Path, required=True)
p.add_argument('--controls', type=Path, required=True)
a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
controls = json.loads(a.controls.read_text())

def curve(name, f):
    keys = controls[name]
    if f <= keys[0][0]:
        return keys[0][1]
    for (lo, x), (hi, y) in zip(keys, keys[1:]):
        if lo <= f <= hi:
            t = (f - lo) / (hi - lo)
            return x + (y - x) * t * t * (3 - 2 * t)
    return keys[-1][1]

bpy.ops.wm.open_mainfile(filepath=str(a.scene))
scene = bpy.context.scene
rig = bpy.data.objects['Templar']
source_action = rig.animation_data.action
source_action.use_fake_user = True
carrier = bpy.data.objects['R21 | sheathed longsword carrier']
scene.frame_set(144)
fit.update()
relative = fit.world(rig, rig.pose.bones['mixamorig:Hips']).inverted() @ carrier.matrix_world
mouth = Vector((0, 0, max(v.co.z for v in carrier.data.vertices)))
pivot = relative @ mouth
final_height = fit.position(rig, rig.pose.bones['mixamorig:Hips']).z
bank = json.loads(scene['r12_bank'])
garments = [bpy.data.objects[bank['copies']['Hospitaller R11 | ' + role]] for role in ('shoulder mantle', 'back cape')]
for o in scene.objects:
    o.hide_viewport = o.type == 'MESH'
    o.hide_set(o.type == 'MESH')
rows = []
source_poses = {}
for frame in range(1, 145):
    scene.frame_set(frame)
    fit.update()
    source_poses[frame] = {b.name: b.matrix_basis.copy() for b in rig.pose.bones}
cloth_after = {o.name: [] for o in garments}
matrices = []
shield_after = {o.name: [] for o in scene.objects if o.name.startswith('R21 transfer | ') and 'lance' not in o.name.lower() and 'pennon' not in o.name.lower()}
for frame in range(1, 145):
    rig.animation_data.action = source_action
    scene.frame_set(frame)
    for name, matrix in source_poses[frame].items():
        rig.pose.bones[name].matrix_basis = matrix
    fit.update()
    bones = {b.name: fit.world(rig, b).copy() for b in rig.pose.bones}
    source_shields = {n: bpy.data.objects[n].matrix_world.copy() for n in shield_after}
    source_chest = bones['mixamorig:Spine2']
    hip = rig.pose.bones['mixamorig:Hips']
    target = bones[hip.name].copy()
    amount = curve('hip_correction', frame)
    target.translation.x *= 1 - amount
    target.translation.z += amount * (final_height - target.translation.z)
    hip.matrix = rig.matrix_world.inverted() @ target
    fit.update()
    # Reach through the torso while keeping the pelvis over the saddle.
    lean = -math.atan2(target.translation.x - bones[hip.name].translation.x, .48)
    for part, portion in (('Spine', .55), ('Spine1', .30), ('Spine2', .15)):
        bone = rig.pose.bones['mixamorig:' + part]
        fit.set_rotation(rig, bone, Quaternion((0, 1, 0), lean * portion) @ fit.world(rig, bone).to_quaternion())
    fit.set_rotation(rig, rig.pose.bones['mixamorig:Head'], bones['mixamorig:Head'].to_quaternion())
    observations = {}
    for side in ('Left', 'Right'):
        for kind, distal, lower in (('leg', 'Foot', 'Leg'), ('arm', 'Hand', 'ForeArm')):
            if amount == 0 and (kind != 'arm' or side != 'Left' or curve('elbow', frame) == 0):
                continue
            old = bones['mixamorig:' + side + distal]
            guide = bones['mixamorig:' + side + lower].translation
            if kind == 'arm' and side == 'Left':
                shoulder = fit.position(rig, rig.pose.bones['mixamorig:LeftArm'])
                axis = (old.translation - shoulder).normalized()
                guide = shoulder + Quaternion(axis, math.radians(curve('elbow', frame))) @ (guide - shoulder)
            try:
                observations[side + kind] = fit.limb(rig, side, kind, old.translation, guide, foot_q=old.to_quaternion())
            except AssertionError as exc:
                raise AssertionError((frame, side, kind, 'Native-length contact infeasible')) from exc
    new_chest = fit.world(rig, rig.pose.bones['mixamorig:Spine2'])
    delta = new_chest @ source_chest.inverted()
    for o in garments:
        assert len(o.data.shape_keys.key_blocks) == 145
        co = np.array([v.co[:] for v in o.data.shape_keys.key_blocks[frame].data])
        cloth_after[o.name].append((np.array(delta) @ np.column_stack((co, np.ones(len(co)))).T).T[:, :3].astype(np.float32))
    pole = curve('pitch', frame)
    outward = curve('outward', frame)
    swing = Matrix.Rotation(math.radians(outward), 4, 'Z') @ Matrix.Rotation(math.radians(pole), 4, 'X')
    mount = Matrix.Translation(pivot) @ swing @ Matrix.Translation(-pivot) @ relative
    carrier_world = fit.world(rig, hip) @ mount
    matrices.append((frame, {b.name: b.matrix_basis.copy() for b in rig.pose.bones}, carrier_world.copy()))
    # Stored shields are unchanged; held forearm straps follow the corrected forearm.
    shield_delta = fit.world(rig, rig.pose.bones['mixamorig:LeftForeArm']) @ bones['mixamorig:LeftForeArm'].inverted()
    for n in shield_after:
        shield_after[n].append(shield_delta @ source_shields[n] if frame > 101 else source_shields[n])
    rows.append(dict(frame=frame, pitch=pole, outward=outward, elbow=curve('elbow', frame),
                     hip_correction=amount, torso_lean_degrees=math.degrees(lean), limbs=observations))
    if frame % 24 == 0:
        print('FIT', frame, flush=True)
action = source_action.copy()
action.name = 'R26 | Belt clearance mounting candidate'
rig.animation_data.action = action
carrier.rotation_mode = 'QUATERNION'
for name in shield_after:
    o = bpy.data.objects[name]
    if o.animation_data and o.animation_data.action:
        o.animation_data.action.use_fake_user = True
        o.animation_data.action = o.animation_data.action.copy()
        o.animation_data.action.name = 'R26 held shield | ' + name
previous = {}
for frame, poses, carrier_world in matrices:
    scene.frame_set(frame)
    for name, matrix in poses.items():
        b = rig.pose.bones[name]
        b.matrix_basis = matrix
        q = b.rotation_quaternion
        if name in previous and q.dot(previous[name]) < 0:
            b.rotation_quaternion = -q
        previous[name] = b.rotation_quaternion.copy()
        b.keyframe_insert('location', frame=frame)
        b.keyframe_insert('rotation_quaternion', frame=frame)
    fit.update()
    for _ in range(2):
        carrier.matrix_world = carrier_world
        fit.update()
    if 'carrier' in previous and carrier.rotation_quaternion.dot(previous['carrier']) < 0:
        carrier.rotation_quaternion = -carrier.rotation_quaternion
    previous['carrier'] = carrier.rotation_quaternion.copy()
    carrier.keyframe_insert('location', frame=frame)
    carrier.keyframe_insert('rotation_quaternion', frame=frame)
    for name, values in shield_after.items():
        o = bpy.data.objects[name]
        o.matrix_world = values[frame - 1]
        if name in previous and o.rotation_quaternion.dot(previous[name]) < 0:
            o.rotation_quaternion = -o.rotation_quaternion
        previous[name] = o.rotation_quaternion.copy()
        o.keyframe_insert('location', frame=frame)
        o.keyframe_insert('rotation_quaternion', frame=frame)
for name, values in cloth_after.items():
    for frame, co in enumerate(values, 1):
        bpy.data.objects[name].data.shape_keys.key_blocks[frame].data.foreach_set('co', co.ravel())
for act in (action, carrier.animation_data.action, *(bpy.data.objects[n].animation_data.action for n in shield_after)):
    for layer in act.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    for k in fc.keyframe_points:
                        k.interpolation = 'LINEAR'
for o in scene.objects:
    o.hide_viewport = False
    o.hide_set(False)
scene.frame_set(1)
fit.update()
a.out.mkdir(parents=True, exist_ok=False)
candidate = a.out / 'crusader_mount_belt_r26.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(candidate))
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
(a.out / 'motion.json').write_text(json.dumps(dict(state='PROPOSED', source_sha256=sha(a.scene), candidate_sha256=sha(candidate),
                                                controls=controls, samples=rows), indent=2))
