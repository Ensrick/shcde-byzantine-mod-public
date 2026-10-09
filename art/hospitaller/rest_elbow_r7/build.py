"""Correct only the right rest arm with a native-rest calibrated hinge."""
import argparse
import hashlib
import importlib.util
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / 'tools'))
import anim_cookbook as ac
from guard import RestGuard, frame, observation

spec = importlib.util.spec_from_file_location('native_fit', HERE.parent / 'mounted_posture_r14/fit.py')
fit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fit)
P = 'mixamorig:'
SOURCE_HASH = '7ffa7d6dba4d97ab0e6cb83669ee2174199b5a1039a059ac16fab6bb1f21602d'


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--guide', type=float, nargs=3, default=(-.65,.08,-.5))
    parser.add_argument('--wrist-offset', type=float, nargs=3, default=(-.1,0,0))
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    assert sha(args.source) == SOURCE_HASH
    args.out.mkdir(parents=True, exist_ok=False)
    receipt = json.loads((args.source.parent/'fit.json').read_text())
    bpy.ops.wm.open_mainfile(filepath=str(args.source), load_ui=False, use_scripts=False)
    scene, rig = bpy.context.scene, bpy.data.objects['Templar']
    scene.frame_set(270)
    for action in bpy.data.actions:
        action.use_fake_user = True
    rig.animation_data_clear()
    guard = RestGuard(rig)
    baseline = observation(rig, guard.calibration)
    try:
        guard.check()
        raise AssertionError('Rejected R6 unexpectedly passes anatomy guard')
    except ValueError as error:
        baseline_rejection = str(error)
    upper, lower, hand = [rig.pose.bones[P+'Right'+n] for n in ('Arm','ForeArm','Hand')]
    hand_world = fit.world(rig, hand).copy()
    a, c = upper.head.copy(), hand.head.copy()+Vector(args.wrist_offset)
    l1, l2 = (upper.tail-upper.head).length, (lower.tail-lower.head).length
    elbow = fit.elbow_circle(a, c, l1, l2, a+Vector(args.guide))
    u, v = (elbow-a).normalized(), (c-elbow).normalized()
    normal = u.cross(v).normalized()

    old_hand_q = hand_world.to_quaternion()
    blade_points,_ = fit.evaluated(bpy.data.objects['Foot R6 | Blade_low'])
    coordinates = np.array([tuple(p) for p in blade_points])
    _, vectors = np.linalg.eigh(np.cov(coordinates.T))
    original_blade = Vector(vectors[:,-1]).normalized()
    if original_blade.z > 0:
        original_blade.negate()
    sword_axis = old_hand_q.inverted() @ original_blade
    metal_shapes = {}
    for gear in receipt['gear']:
        if gear['bone']=='RightHand' and not gear['object'].endswith('Hild_low'):
            points,faces = fit.evaluated(bpy.data.objects[gear['object']])
            metal_shapes[gear['object']] = ([hand_world.inverted() @ p for p in points], faces)
    world_lower = rig.matrix_world.to_quaternion() @ v
    neutral = (old_hand_q @ Vector((0,1,0))).rotation_difference(world_lower) @ old_hand_q
    orientations = []
    tangent = world_lower.orthogonal().normalized()
    for bend in (15,20,25,30):
        for direction in range(0,360,20):
            axis = Quaternion(world_lower,math.radians(direction)) @ tangent
            bent = Quaternion(axis,math.radians(bend)) @ neutral
            hand_axis = bent @ Vector((0,1,0))
            for roll in range(-180,180,10):
                q = Quaternion(hand_axis,math.radians(roll)) @ bent
                blade = q @ sword_axis
                desired_hand = Matrix.LocRotScale(rig.matrix_world @ c,q,hand_world.to_scale())
                bottom = min((desired_hand @ p).z for p in metal_shapes['Foot R6 | Blade_low'][0])
                if bottom < .03 or blade.z > -.6 or abs(blade.x) > .38:
                    continue
                score = -blade.z + .25*blade.dot(original_blade) - .005*old_hand_q.rotation_difference(q).angle
                orientations.append((score,q,bend,roll))
    orientations.sort(key=lambda row:row[0],reverse=True)

    def apply():
        upper_q = (frame(normal,u) @ guard.calibration['upper_calibration']).to_quaternion()
        lower_q = (frame(normal,v) @ guard.calibration['lower_calibration']).to_quaternion()
        fit.set_rotation(rig, upper, rig.matrix_world.to_quaternion() @ upper_q)
        fit.set_rotation(rig, lower, rig.matrix_world.to_quaternion() @ lower_q)
        hand_rest = (lower.bone.matrix_local.inverted() @ hand.bone.matrix_local).to_quaternion()
        attempts=0
        for score,q,bend,roll in orientations:
            for fore_roll in (0,-20,20,-40,40,-60,60):
                proposed_lower = rig.matrix_world.to_quaternion() @ lower_q @ Quaternion(Vector((0,1,0)),math.radians(fore_roll))
                proposed_hand = (proposed_lower @ hand_rest).inverted() @ q
                _,twist = proposed_hand.to_swing_twist('Y')
                if abs(math.degrees(twist))>guard.limits['wrist_twist_max']:
                    continue
                attempts+=1
                assert attempts<=120, 'Bounded coupled orientation search exhausted'
                fit.set_rotation(rig,lower,proposed_lower)
                fit.set_rotation(rig,hand,q)
                try:
                    guard.check()
                    bp,bf = fit.evaluated(bpy.data.objects['Foot R1 | body'])
                    desired = fit.world(rig,hand)
                    if any(fit.crossings([desired @ p for p in points],faces,bp,bf)
                           for points,faces in metal_shapes.values()):
                        continue
                    return
                except ValueError:
                    continue
        raise ValueError('No bounded palm/forearm orientation')

    try:
        measured = guard.attempt(apply)
    except Exception as error:
        (args.out/'rejected.json').write_text(json.dumps(dict(baseline=baseline, baseline_rejection=baseline_rejection, guide=args.guide, rejection=str(error)),indent=2)+'\n')
        raise
    assert (hand.head-c).length < 2e-5
    (args.out/'pose_probe.json').write_text(json.dumps(dict(anatomy=measured,guide=args.guide,wrist_offset=args.wrist_offset),indent=2)+'\n')
    negative_tests = []
    twist_delta = 100 if measured['forearm_twist']>=0 else -100
    for axis, degrees, label in [('Y',twist_delta,'forearm excessive twist'),('X',60,'off-hinge rotation')]:
        before = tuple(lower.rotation_quaternion)
        try:
            guard.attempt(lambda: setattr(lower, 'rotation_quaternion', lower.rotation_quaternion @ Quaternion(Vector((axis=='X',axis=='Y',0)), math.radians(degrees))))
            raise AssertionError('Negative fixture passed: '+label)
        except ValueError as error:
            assert tuple(lower.rotation_quaternion) == before, 'Rollback drift'
            negative_tests.append(dict(case=label, rejected=True, reason=str(error), exact_rollback=True))
    keys = {}
    for bone in rig.pose.bones:
        for path, values in [('rotation_quaternion',bone.rotation_quaternion),('location',bone.location),('scale',bone.scale)]:
            for i,value in enumerate(values):
                keys[(f'pose.bones["{bone.name}"].'+path,i)] = [1,value,270,value]
    guard.check()
    ac.write_keys('Foot R7 | guarded right-elbow rest static',rig,keys)
    scene.frame_set(270)
    for gear in receipt['gear']:
        if gear['bone'] == 'RightHand':
            bpy.data.objects[gear['object']].matrix_world = fit.world(rig,hand) @ Matrix(gear['mount'])
    fit.update()
    bpy.context.preferences.filepaths.save_version = 0
    output = args.out/'rest_elbow_r7.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(output),compress=True)
    receipt.update(r7_source_sha256=sha(args.source),candidate_sha256=sha(output),
        r7_baseline=baseline,r7_baseline_rejection=baseline_rejection,r7_anatomy=measured,
        r7_limits=guard.limits,r7_guide=args.guide,r7_wrist_offset=args.wrist_offset,r7_negative_tests=negative_tests)
    (args.out/'fit.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps(dict(baseline=baseline,candidate=measured,negative_tests=negative_tests)),flush=True)


if __name__ == '__main__':
    main()
