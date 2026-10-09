"""Bounded native-rest arm fit; sword follows the preserved physical fist mount."""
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
sys.path.insert(0, str(HERE.parents[1]/'tools'))
import anim_cookbook as ac
from guard import P, RestGuard, frame, observation
from solve import candidates_for_grip

spec = importlib.util.spec_from_file_location('native_fit_r8', HERE.parent/'mounted_posture_r14/fit.py')
fit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fit)
SOURCE_HASH = '8b9c6429aee686b77e919936a77d393d3f47dfd86fa24aa8d63df8ffdd7474fd'


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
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
    upper, lower, hand = [rig.pose.bones[P+'Right'+n] for n in ('Arm','ForeArm','Hand')]
    old_hand = fit.world(rig, hand).copy()
    points, _ = fit.evaluated(bpy.data.objects['Foot R6 | Blade_low'])
    _, axes = np.linalg.eigh(np.cov(np.array([tuple(p) for p in points]).T))
    blade = Vector(axes[:, -1]).normalized()
    if blade.z > 0:
        blade.negate()
    sword_axis = old_hand.to_quaternion().inverted() @ blade
    guard = RestGuard(rig, sword_axis)
    baseline = observation(rig, guard.calibration)
    try:
        guard.check()
        raise AssertionError('Rejected R7 passes stricter rest guard')
    except ValueError as error:
        red = str(error)
    a, old_c = upper.head.copy(), hand.head.copy()
    l1, l2 = upper.length, lower.length
    upper_rest = (upper.parent.matrix @ upper.parent.bone.matrix_local.inverted() @ upper.bone.matrix_local).to_quaternion()
    lower_rest = (upper.bone.matrix_local.inverted() @ lower.bone.matrix_local).to_quaternion()
    hand_rest = (lower.bone.matrix_local.inverted() @ hand.bone.matrix_local).to_quaternion()
    world_q = rig.matrix_world.to_quaternion()
    shapes = {}
    cloth_shapes = {role:fit.evaluated(bpy.data.objects['R6 | fitted static '+role]) for role in ('cloak','mantle')}
    grip_points,grip_faces = fit.evaluated(bpy.data.objects['Foot R6 | Hild_low'])
    grip_shape = ([old_hand.inverted() @ v for v in grip_points],grip_faces)
    for item in receipt['gear']:
        if item['bone'] == 'RightHand' and not item['object'].endswith('Hild_low'):
            p, f = fit.evaluated(bpy.data.objects[item['object']])
            shapes[item['object']] = ([old_hand.inverted() @ v for v in p], f)
    profile = guard.native_profile()
    bends = []
    for angle in (0, 5, 10, 15, 20, 25):
        for azimuth in ((0,) if angle == 0 else range(0, 360, 30)):
            axis = Vector((math.cos(math.radians(azimuth)), 0, math.sin(math.radians(azimuth))))
            for roll in (0, -5, 5, -10, 10):
                bends.append((Quaternion(axis, math.radians(angle)) @ Quaternion(Vector((0,1,0)), math.radians(roll)), angle, roll))
    candidates = []
    near = []
    screened = 0
    for dx in (0, -.1, .1):
        for dy in (0, -.2, -.4, -.6):
            for dz in (0, .2, .4, .6):
                c = old_c + Vector((dx,dy,dz))
                for gx,gy,gz in ((-.2,.4,-.65),(-.4,.4,-.65),(-.65,.4,-.65),
                                 (-.2,.08,-.65),(-.4,.08,-.65),(-.65,.08,-.65),
                                 (-.2,-.3,-.65),(-.4,-.3,-.65),(-.65,-.3,-.65)):
                        elbow = fit.elbow_circle(a,c,l1,l2,a+Vector((gx,gy,gz)))
                        u,v = (elbow-a).normalized(), (c-elbow).normalized()
                        normal = u.cross(v).normalized()
                        uq = (frame(normal,u) @ guard.calibration['upper_calibration']).to_quaternion()
                        _, twist = (upper_rest.inverted() @ uq).to_swing_twist('Y')
                        if abs(math.degrees(twist)) > 74.9:
                            continue
                        lq0 = (frame(normal,v) @ guard.calibration['lower_calibration']).to_quaternion()
                        for fore_roll in (0,-15,15,-30,30,-45,45,-60,60):
                            lq = lq0 @ Quaternion(Vector((0,1,0)), math.radians(fore_roll))
                            raw = (uq @ lower_rest).inverted() @ lq
                            euler = raw.to_euler('XYZ')
                            if any(not profile['min_'+axis]+1e-5 <= value <= profile['max_'+axis]-1e-5
                                   for axis,value in zip(('x','y','z'),euler)):
                                continue
                            for wrist,angle,roll in bends:
                                screened += 1
                                hq = world_q @ lq @ hand_rest @ wrist
                                if math.degrees((world_q @ v).angle(hq @ Vector((0,1,0))))>30:
                                    continue
                                direction = hq @ sword_axis
                                penalty = max(0,direction.z+.6)+max(0,.2+direction.y)+max(0,abs(direction.x)-.4)
                                if len(near)<8 or penalty<near[-1]['penalty']:
                                    near.append(dict(penalty=penalty,direction=list(direction),angle=angle,roll=roll,fore_roll=fore_roll,
                                                     offset=[dx,dy,dz],guide=[gx,gy,gz]))
                                    near.sort(key=lambda r:r['penalty'])
                                    near=near[:8]
                                if direction.z > -.6 or -direction.y < .2 or abs(direction.x) > .4:
                                    continue
                                desired = Matrix.LocRotScale(rig.matrix_world @ c,hq,old_hand.to_scale())
                                bottom = min((desired @ p).z for p in shapes['Foot R6 | Blade_low'][0])
                                if bottom < .04:
                                    continue
                                score = .08*angle + .02*abs(roll) + .025*abs(fore_roll) + 2*(c-old_c).length + .5*abs(direction.x)
                                candidates.append((score,uq,lq,hq,c,elbow,dict(wrist_bend_trial=angle,wrist_roll_trial=roll,forearm_roll_trial=fore_roll,offset=[dx,dy,dz],guide=[gx,gy,gz],blade_direction=list(direction),bottom=bottom)))
    if not candidates:
        candidates = candidates_for_grip(rig,guard,upper_rest,lower_rest,hand_rest,old_hand,sword_axis,a,old_c,l1,l2,
                                        shapes['Foot R6 | Blade_low'][0])
    candidates.sort(key=lambda row: row[0])
    print(json.dumps(dict(screened=screened,eligible=len(candidates),best=[r[-1] for r in candidates[:5]],near=near,sword_axis=list(sword_axis),hand_rest=list(hand_rest))),flush=True)
    attempts = []

    def apply():
        for row in candidates[:20]:
            score,uq,lq,hq,c,elbow,parameters = row
            fit.set_rotation(rig,upper,world_q @ uq)
            fit.set_rotation(rig,lower,world_q @ lq)
            fit.set_rotation(rig,hand,hq)
            try:
                measured = guard.check()
                assert (hand.head-c).length < 2e-5
                bp,bf = fit.evaluated(bpy.data.objects['Foot R1 | body'])
                desired = fit.world(rig,hand)
                contacts = {name:len(fit.crossings([desired @ p for p in ps],faces,bp,bf)) for name,(ps,faces) in shapes.items()}
                garments = {name:{role:len(fit.crossings([desired @ p for p in ps],faces,cp,cf))
                                  for role,(cp,cf) in cloth_shapes.items()}
                            for name,(ps,faces) in {**shapes,'Foot R6 | Hild_low':grip_shape}.items()}
                attempts.append(dict(parameters=parameters,contacts=contacts,sword_garments=garments))
                if any(contacts.values()) or any(value for row in garments.values() for value in row.values()):
                    continue
                receipt.update(r8_parameters=parameters,r8_anatomy=measured)
                return
            except ValueError as error:
                attempts.append(dict(parameters=parameters,rejected=str(error)))
        raise ValueError('No comfortable down-forward grip in bounded top20 evaluated trials')

    try:
        measured = guard.attempt(apply)
    except Exception as error:
        (args.out/'rejected.json').write_text(json.dumps(dict(baseline=baseline,baseline_RED=red,screened=screened,eligible=len(candidates),near=near,sword_axis=list(sword_axis),hand_rest=list(hand_rest),attempts=attempts,rejection=str(error)),indent=2)+'\n')
        raise
    negatives = []
    for degrees in (-90,90):
        before = tuple(hand.rotation_quaternion)
        try:
            guard.attempt(lambda: setattr(hand,'rotation_quaternion',hand.rotation_quaternion @ Quaternion(Vector((0,1,0)),math.radians(degrees))))
            raise AssertionError('Excessive wrist-roll negative passed')
        except ValueError as error:
            assert tuple(hand.rotation_quaternion) == before
            negatives.append(dict(case='native hand axial roll '+str(degrees),rejected=True,exact_rollback=True,reason=str(error)))
    keys = {}
    for bone in rig.pose.bones:
        for path,values in [('rotation_quaternion',bone.rotation_quaternion),('location',bone.location),('scale',bone.scale)]:
            for i,value in enumerate(values):
                keys[(f'pose.bones["{bone.name}"].'+path,i)] = [1,value,270,value]
    guard.check()
    ac.write_keys('Foot R8 | neutral wrist sword-down rest static',rig,keys)
    scene.frame_set(270)
    for item in receipt['gear']:
        if item['bone'] == 'RightHand':
            bpy.data.objects[item['object']].matrix_world = fit.world(rig,hand) @ Matrix(item['mount'])
    fit.update()
    bpy.context.preferences.filepaths.save_version = 0
    output = args.out/'rest_wrist_r8.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(output),compress=True)
    receipt.update(r8_source_sha256=sha(args.source),candidate_sha256=sha(output),
                   r8_sword_axis=list(sword_axis),r8_baseline=baseline,r8_baseline_RED=red,
                   r8_screened=screened,r8_attempts=attempts,r8_negative_tests=negatives)
    (args.out/'fit.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps(dict(candidate=measured,parameters=receipt['r8_parameters'],negatives=negatives)),flush=True)


if __name__ == '__main__':
    main()
