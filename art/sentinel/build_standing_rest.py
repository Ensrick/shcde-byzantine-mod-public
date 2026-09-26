"""Archer's former sit slots as a standing, low-bow rest.

Phases 1-11 ease out of the B3 shot/idle guard, phases 12-15 remain standing
with a very small breath, and the carrier plays 11-1 to stand at attention.
"""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Quaternion, Vector

HERE = Path(__file__).resolve().parent
ART = HERE.parent
sys.path[:0] = [str(HERE), str(ART / 'hoplite' / 'actions'), str(ART / 'tools')]
import core_common as c
import b1_common as b1
import anim_cookbook as ac

data = json.loads((ART / 'hoplite' / 'actions' / 'b3' / 'rest.json').read_text('utf8'))
entry = data['actions']['Hoplite_B3_Rest_Phases']
source = [{n: (Quaternion(entry['rotation_quaternion'][n][i]),
               Vector(entry['location'][n][i]) if n in entry['location'] else Vector())
           for n in b1.BODY} for i in (0, 11)]
ctx = b1.Ctx()
rig = c.RIG
scene = bpy.context.scene
c.attach_carry_bow(ctx)
guard = c.guard_pose()
b1.apply_pose(ctx, guard)
ankles = {s: (rig.matrix_world @ rig.pose.bones[f'foot_{s}'].head).copy() for s in 'lr'}
foot_rot = {s: rig.pose.bones[f'foot_{s}'].matrix.to_quaternion().copy() for s in 'lr'}
guard_palm = rig.matrix_world @ rig.pose.bones['hand_l'].matrix @ c.b2.palm_socket('l')
guard_bow = c.BOW.matrix_world.copy()
bow_relative = guard_palm.inverted() @ guard_bow
bow_local_grip = guard_bow.inverted() @ guard_palm.translation
string_relative = guard_bow.inverted() @ c.STRING.matrix_world
low_arm, low_report = c.low_bow_arm(ctx)


def ease(t):
    return t * t * (3 - 2 * t)


def copy_pose(p):
    return {n: (q.copy(), loc.copy()) for n, (q, loc) in p.items()}


core = ('spine_01', 'spine_02', 'spine_03', 'neck_01', 'Head',
        'clavicle_l', 'clavicle_r')
poses = []
for i in range(11):
    u = ease(i / 10)
    row = copy_pose(guard)
    for n in core:
        delta = source[0][n][0].inverted() @ source[1][n][0]
        q, loc = row[n]
        row[n] = (q @ Quaternion().slerp(delta, u), loc)
    for n in ('upperarm_l', 'lowerarm_l', 'hand_l'):
        q, loc = row[n]
        row[n] = (q.slerp(low_arm[n][0], u), loc)
    q, loc = row['upperarm_r']
    row['upperarm_r'] = (Quaternion((1, 0, 0), math.radians(-6 * u)) @ q, loc)
    q, loc = row['pelvis']
    row['pelvis'] = (Quaternion((0, 1, 0), math.radians(3 * u)) @ q,
                     loc + Vector((-.035 * u, 0, -.012 * u)))
    if i:
        b1.apply_pose(ctx, row)
        for s in 'lr':
            b1.solve_leg(ctx, s, ankles[s], foot_rot[s])
        row = b1.capture(rig)
    poses.append(row)
poses[0] = copy_pose(guard)
rest = copy_pose(poses[-1])

# Phase 12 is the long hold; the carrier also alternates 12-15 and eventually
# returns from 15 to 12.  Their endpoint poses match exactly.
for angle, lift in ((0.0, 0.0), (.30, .001), (.45, .0015), (0.0, 0.0)):
    row = copy_pose(rest)
    if angle:
        for n, share in (('spine_02', .45), ('spine_03', .55)):
            q, loc = row[n]
            row[n] = (Quaternion((1, 0, 0), math.radians(angle * share)) @ q, loc)
        q, loc = row['pelvis']
        row['pelvis'] = (q, loc + Vector((0, 0, lift)))
        b1.apply_pose(ctx, row)
        for s in 'lr':
            b1.solve_leg(ctx, s, ankles[s], foot_rot[s])
        row = b1.capture(rig)
    poses.append(row)
assert len(poses) == 15

old = bpy.data.actions.get('Sentinel_Standing_Rest')
if old:
    bpy.data.actions.remove(old)
action = b1.write_action(ctx, 'Sentinel_Standing_Rest', range(1, 16), poses)
c.add_digits(action, range(1, 16))

bow = bpy.data.objects.get('Sentinel_Bow_Standing_Rest')
if not bow:
    bow = c.BOW.copy()
    bow.data = c.BOW.data.copy()
    bow.name = 'Sentinel_Bow_Standing_Rest'
    scene.collection.objects.link(bow)
bow.parent = rig
bow.parent_type = 'OBJECT'
bow.parent_bone = ''
bow.matrix_parent_inverse = Matrix.Identity(4)
bow.rotation_mode = 'QUATERNION'
string = bpy.data.objects.get('Sentinel_Bowstring_Standing_Rest')
if not string:
    string = c.STRING.copy()
    string.data = c.STRING.data.copy()
    string.name = 'Sentinel_Bowstring_Standing_Rest'
    scene.collection.objects.link(string)
string.parent = bow
string.parent_type = 'OBJECT'
string.parent_bone = ''
string.matrix_parent_inverse = Matrix.Identity(4)

keys = {}
bow_centres = []
bow_axes = []
for phase, pose in enumerate(poses, 1):
    b1.apply_pose(ctx, pose)
    palm = rig.matrix_world @ rig.pose.bones['hand_l'].matrix @ c.b2.palm_socket('l')
    u = ease(min(1.0, (phase - 1) / 10))
    rotation = palm.to_quaternion() @ bow_relative.to_quaternion().slerp(Quaternion(), u)
    world = Matrix.Translation(palm.translation - rotation.to_matrix() @ bow_local_grip) @ (
        rotation.to_matrix().to_4x4())
    local = rig.matrix_world.inverted() @ world
    q = local.to_quaternion()
    for j in range(3):
        keys.setdefault(('location', j), []).extend((phase, local.translation[j]))
    for j in range(4):
        keys.setdefault(('rotation_quaternion', j), []).extend((phase, q[j]))
    bow_centres.append(world.translation.z)
    bow_axes.append((world.to_3x3() @ Vector((0, 0, 1))).normalized())
old = bpy.data.actions.get('Sentinel_Bow_Standing_Rest_Path')
if old:
    bpy.data.actions.remove(old)
bow_action = ac.write_keys('Sentinel_Bow_Standing_Rest_Path', bow, keys)
bow_action.use_fake_user = True
ac.play(bow, bow_action)
b1.apply_pose(ctx, poses[0])
scene.frame_set(1)
string.matrix_world = bow.matrix_world @ string_relative
bow.hide_render = string.hide_render = True

active = sum(max(math.degrees(poses[0][n][0].rotation_difference(p[n][0]).angle)
                 for p in poses) > .5 for n in b1.BODY)
step, after = b1.max_step_deg(poses)
ankle_drift = {}
for s in 'lr':
    points = []
    for pose in poses:
        b1.apply_pose(ctx, pose)
        points.append((rig.matrix_world @ rig.pose.bones[f'foot_{s}'].head).copy())
    ankle_drift[s] = round(max((p - points[0]).length for p in points) * 1000, 2)
report = {
    'carrier': 'Archer sit/rest slots 704-718, one front-facing block',
    'ranges': {'settle': '1-11', 'rest': '12-15', 'stand_up': '11-1 reversed'},
    'source': 'art/hoplite/actions/b3/rest.json',
    'active_body_bones': active, 'max_phase_step_deg': step,
    'max_step_after_phase': after + 1 if after is not None else None,
    'guard_join_deg': round(b1.pose_angle(poses[0], guard), 4),
    'settle_to_rest_deg': round(b1.pose_angle(poses[10], poses[11]), 4),
    'rest_loop_seam_deg': round(b1.pose_angle(poses[11], poses[14]), 4),
    'ankle_drift_mm': ankle_drift,
    'low_bow_grip': low_report,
    'bow_centre_rest_m': round(bow_centres[11], 3),
    'bow_axis_off_vertical_rest_deg': round(math.degrees(bow_axes[11].angle(Vector((0, 0, 1)))), 2),
}
path = HERE / 'standing_rest_report.json'
c.backup(path)
path.write_text(json.dumps(report, indent=2), encoding='utf8')
c.save()
print('SENTINEL_STANDING_REST', json.dumps(report))
