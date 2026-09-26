"""Archer celebrate: a whole-body rise with the bow raised overhead.

The reviewed Hoplite B3 cheer supplies shoulder, torso and leg timing.  It is
layered as local deltas onto the Sentinel's own B3 draw-1 guard, then the left
hand is lifted in a continuous straight-wrist arc with its bow and string.
"""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

HERE = Path(__file__).resolve().parent
ART = HERE.parent
sys.path[:0] = [str(HERE), str(ART / 'hoplite' / 'actions'), str(ART / 'tools')]
import core_common as c
import b1_common as b1
import anim_cookbook as ac

data = json.loads((ART / 'hoplite' / 'actions' / 'b3' / 'celebrate.json').read_text('utf8'))
entry = data['actions']['Hoplite_B3_Celebrate_Phases']
source = [{n: (Quaternion(entry['rotation_quaternion'][n][i]),
               Vector(entry['location'][n][i]) if n in entry['location'] else Vector())
           for n in b1.BODY} for i in range(8)]
ctx = b1.Ctx()
rig = c.RIG
scene = bpy.context.scene
c.attach_carry_bow(ctx)
guard = c.guard_pose()
b1.apply_pose(ctx, guard)
feet = {s: (rig.matrix_world @ rig.pose.bones[f'foot_{s}'].head).copy() for s in 'lr'}
foot_rot = {s: rig.pose.bones[f'foot_{s}'].matrix.to_quaternion().copy() for s in 'lr'}
guard_palm = rig.matrix_world @ rig.pose.bones['hand_l'].matrix @ c.b2.palm_socket('l')
guard_bow = c.BOW.matrix_world.copy()
bow_start_relative = guard_palm.inverted() @ guard_bow
bow_local_grip = guard_bow.inverted() @ guard_palm.translation
string_relative = guard_bow.inverted() @ c.STRING.matrix_world


def smooth(t):
    return t * t * (3 - 2 * t)


def layered(t):
    src = b1.interp(source, t)
    row = {}
    for n in b1.BODY:
        qa, la = source[0][n]
        qb, lb = src[n]
        qg, lg = guard[n]
        row[n] = (qg @ (qa.inverted() @ qb), lg + lb - la if n in b1.MOVE else lg.copy())
    return row


# The native Archer table repeatedly sweeps 4..12 and back.  Phase 1 joins
# the existing bow guard, 4 is the first visible lift, and 12 the apex.
poses = []
for i in range(12):
    u = smooth(i / 11)
    row = layered(3 * u)
    if i:
        # Small crouch then straightening makes the cheer use the entire body.
        q, loc = row['pelvis']
        row['pelvis'] = (q, loc + Vector((.045 * u,
                                           0, -.022 * math.sin(math.pi * u) + .025 * u)))
        b1.apply_pose(ctx, row)
        for s in 'lr':
            target = feet[s]
            if s == 'l':
                target = target + Vector((0, -.12 * u, .065 * math.sin(math.pi * u)))
            b1.solve_leg(ctx, s, target, foot_rot[s])
        row = b1.capture(rig)
    poses.append(row)
poses[0] = {n: (q.copy(), loc.copy()) for n, (q, loc) in guard.items()}

# Solve the high left grip once, then slerp the entire shoulder/elbow/wrist
# chain across all 12 displayed phases.  This avoids per-frame IK elbow flips.
high = Matrix.Translation(Vector((.32, -.12, 1.42)))
apex, apex_grip = c.b2.place_hand_on_shaft(
    ctx, poses[-1], 'l', high, Vector((.55, .12, 1.42)),
    rolls=np.arange(-180, 180, 15), swivels=np.arange(-180, 180, 10), limit=12)
for i, row in enumerate(poses):
    u = smooth(i / 11)
    for n in ('upperarm_l', 'lowerarm_l', 'hand_l'):
        qg, loc = guard[n]
        row[n] = (qg.slerp(apex[n][0], u), loc.copy())
poses[-1] = {n: (q.copy(), loc.copy()) for n, (q, loc) in apex.items()}
poses[0] = {n: (q.copy(), loc.copy()) for n, (q, loc) in guard.items()}

old = bpy.data.actions.get('Sentinel_Celebrate')
if old:
    bpy.data.actions.remove(old)
action = b1.write_action(ctx, 'Sentinel_Celebrate', range(1, 13), poses)
c.add_digits(action, range(1, 13))

bow = bpy.data.objects.get('Sentinel_Bow_Celebrate')
if not bow:
    bow = c.BOW.copy()
    bow.data = c.BOW.data.copy()
    bow.name = 'Sentinel_Bow_Celebrate'
    scene.collection.objects.link(bow)
bow.parent = rig
bow.parent_type = 'OBJECT'
bow.parent_bone = ''
bow.matrix_parent_inverse = Matrix.Identity(4)
bow.rotation_mode = 'QUATERNION'
string = bpy.data.objects.get('Sentinel_Bowstring_Celebrate')
if not string:
    string = c.STRING.copy()
    string.data = c.STRING.data.copy()
    string.name = 'Sentinel_Bowstring_Celebrate'
    scene.collection.objects.link(string)
string.parent = bow
string.parent_type = 'OBJECT'
string.parent_bone = ''
string.matrix_parent_inverse = Matrix.Identity(4)

keys = {}
bow_heights = []
for phase, pose in enumerate(poses, 1):
    b1.apply_pose(ctx, pose)
    palm = rig.matrix_world @ rig.pose.bones['hand_l'].matrix @ c.b2.palm_socket('l')
    # Rotate the bow in its gripped hand from the shot guard to an upright
    # victory pose; its handle remains on the palm throughout.
    u = smooth(min(1.0, (phase - 1) / 6))
    rotation = palm.to_quaternion() @ bow_start_relative.to_quaternion().slerp(Quaternion(), u)
    world = Matrix.Translation(palm.translation - rotation.to_matrix() @ bow_local_grip) @ (
        rotation.to_matrix().to_4x4())
    local = rig.matrix_world.inverted() @ world
    q = local.to_quaternion()
    for j in range(3):
        keys.setdefault(('location', j), []).extend((phase, local.translation[j]))
    for j in range(4):
        keys.setdefault(('rotation_quaternion', j), []).extend((phase, q[j]))
    bow_heights.append(world.translation.z)
old = bpy.data.actions.get('Sentinel_Bow_Celebrate_Path')
if old:
    bpy.data.actions.remove(old)
bow_action = ac.write_keys('Sentinel_Bow_Celebrate_Path', bow, keys)
bow_action.use_fake_user = True
ac.play(bow, bow_action)
b1.apply_pose(ctx, poses[0])
scene.frame_set(1)
string.matrix_world = bow.matrix_world @ string_relative
bow.hide_render = True
string.hide_render = True

active = sum(max(math.degrees(poses[0][n][0].rotation_difference(p[n][0]).angle)
                 for p in poses) > .5 for n in b1.BODY)
step, after = b1.max_step_deg(poses)
left_ankle = []
right_ankle = []
for pose in poses:
    b1.apply_pose(ctx, pose)
    left_ankle.append((rig.matrix_world @ rig.pose.bones['foot_l'].head).copy())
    right_ankle.append((rig.matrix_world @ rig.pose.bones['foot_r'].head).copy())
report = {'carrier': 'Archer celebrate slots 640-687; code requests 643-690',
          'phases': 12, 'facing_pairs': 4, 'updates_per_entry': 3,
          'source': 'art/hoplite/actions/b3/celebrate.json',
          'active_body_bones': active, 'max_phase_step_deg': step,
          'max_step_after_phase': after + 1 if after is not None else None,
          'bow_grip_height_m': [round(min(bow_heights), 3), round(max(bow_heights), 3)],
          'left_foot_travel_m': round(max((p - left_ankle[0]).length for p in left_ankle), 3),
          'right_foot_drift_mm': round(max((p - right_ankle[0]).length for p in right_ankle) * 1000, 1),
          'apex_left_grip': apex_grip,
          'guard_join_deg': round(b1.pose_angle(poses[0], guard), 4)}
path = HERE / 'celebrate_report.json'
c.backup(path)
path.write_text(json.dumps(report, indent=2), encoding='utf8')
c.save()
print('SENTINEL_CELEBRATE', json.dumps(report))
