"""Core-state helpers for the Fire Siphoner; append to the existing actions blend."""
import json
import math
import statistics
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

HERE = Path(__file__).resolve().parent
ART = HERE.parent
sys.path.insert(0, str(ART / 'tools'))
sys.path.insert(0, str(ART / 'hoplite' / 'actions'))
sys.path.insert(0, str(ART / 'outfits'))
import anim_cookbook as ac
import attachment_sockets as sockets
import b1_common as b1
import b2_common as b2
import b3_common as b3
from outfit_common import backup

RIG = bpy.data.objects['Shared_Humanoid_CC0_Rig']
ROOT = bpy.data.objects['Shared_Humanoid_Height']
SIPHON = bpy.data.objects['Sol_Hand_Siphon']
FRAMES = json.loads((HERE / 'attachment_frames_fire_siphoner.json').read_text('utf8'))
GRIP = json.loads((HERE / 'grip' / 'power_grip_hand_local_b3.json').read_text('utf8'))
PALM = FRAMES['body_sockets']['right_palm_siphon_grip']
FORE = FRAMES['prop_sockets']['siphon_foregrip']
b2.PALM = PALM
b2.GRIP = FRAMES['prop_sockets']['siphon_rear_grip']
b2.GRIP_HEIGHT = 0.0
b2.SPEAR = SIPHON.name
b2.DIGITS = {n: Quaternion(q) for n, q in GRIP['digit_pose']['rotation_wxyz'].items()}


def rest_pose(ctx, frame=16):
    return b1.sample(ctx, bpy.data.actions['Fire_Siphoner_Rest'], [frame])[0]


def ground_speed(ctx, poses, plant_height=0.03):
    rows = []
    for pose in poses:
        b1.apply_pose(ctx, pose)
        rows.append({s: (RIG.matrix_world @ RIG.pose.bones[f'foot_{s}'].head,
                         b1.sole_min(ctx, s)) for s in 'lr'})
    speeds = [rows[(i+1) % len(rows)][s][0].y - rows[i][s][0].y
              for i in range(len(rows)) for s in 'lr'
              if rows[i][s][1] - b1.GROUND_Z < plant_height
              and rows[(i+1) % len(rows)][s][1] - b1.GROUND_Z < plant_height]
    return statistics.median(speeds) if speeds else 0.0


def smooth_arms(poses, amount=0.3, passes=2):
    out = poses
    for _ in range(passes):
        nxt = []
        for i, pose in enumerate(out):
            row = dict(pose)
            for n in ('upperarm_r', 'lowerarm_r'):
                q, loc = pose[n]
                avg = out[(i-1) % len(out)][n][0].slerp(out[(i+1) % len(out)][n][0], 0.5)
                row[n] = (q.slerp(avg, amount), loc.copy())
            row['hand_r'] = (b2.WRIST_STRAIGHT.copy(), pose['hand_r'][1].copy())
            nxt.append(row)
        out = nxt
    return out


def solve_left(ctx, poses, cyclic=True, harmonics=2):
    """Keep the support glove on the rail with a smooth roll/swivel branch."""
    first = []
    reports = []
    prev_roll, prev_swivel = 0.0, 0.0
    for i, pose in enumerate(poses):
        b1.apply_pose(ctx, pose)
        support = SIPHON.matrix_world @ b2.L(FORE)
        shoulder = RIG.matrix_world @ RIG.pose.bones['upperarm_l'].head
        if i == 0:
            rolls = np.arange(-180.0, 180.0, 20.0)
            swivels = np.arange(-180.0, 180.0, 10.0)
        else:
            rolls = np.arange(prev_roll - 20.0, prev_roll + 20.1, 5.0)
            swivels = np.arange(prev_swivel - 20.0, prev_swivel + 20.1, 5.0)
        out, rep = b2.place_hand_on_shaft(ctx, pose, 'l', support,
                                           shoulder + Vector((0.40,0,-0.16)),
                                           rolls=rolls, swivels=swivels, limit=8.0)
        first.append(out); reports.append(rep)
        prev_roll, prev_swivel = rep['roll_deg'], rep['swivel_deg']
    if cyclic:
        rolls = b3.cyclic_smooth([r['roll_deg'] for r in reports], harmonics)
        swivels = b3.cyclic_smooth([r['swivel_deg'] for r in reports], harmonics)
    else:
        rolls = [r['roll_deg'] for r in reports]
        swivels = [r['swivel_deg'] for r in reports]
    final = []
    for pose, roll, swivel in zip(poses, rolls, swivels):
        b1.apply_pose(ctx, pose)
        support = SIPHON.matrix_world @ b2.L(FORE)
        shoulder = RIG.matrix_world @ RIG.pose.bones['upperarm_l'].head
        best = b2.shaft_hand(ctx, 'l', support, shoulder + Vector((0.40,0,-0.16)),
                             rolls=[roll], swivels=[swivel], refine=False, limit=8.0)
        b2.apply_arm(ctx, 'l', best)
        final.append(b1.capture(RIG))
    return final, reports


def grip_report(ctx, poses):
    rights, lefts, knuckles, gaps = [], [], [], []
    for pose in poses:
        b1.apply_pose(ctx, pose)
        right_frame = b2.spear_world(ctx)
        support = SIPHON.matrix_world @ b2.L(FORE)
        palm_l = RIG.matrix_world @ RIG.pose.bones['hand_l'].matrix @ b2.palm_socket('l')
        rights.append(b2.wrist_bend(ctx, 'r'))
        lefts.append(b2.wrist_bend(ctx, 'l'))
        knuckles.append(b2.knuckle_angle(ctx, right_frame))
        gaps.append((palm_l.translation-support.translation).length * 1000)
    return {'right_wrist_deg_max':round(max(rights),2),
            'left_wrist_deg_max':round(max(lefts),2),
            'knuckle_deg_max':round(max(knuckles),2),
            'left_support_miss_mm_max':round(max(gaps),2)}


def elbow_report(ctx, poses, side):
    return {k:v for k,v in b3.elbow_path(ctx, poses, side=side).items() if k != 'step_mm'}


def add_grip_keys(action, frames):
    keys = {}
    for bone, q in GRIP['digit_pose']['rotation_wxyz'].items():
        path = f'pose.bones["{bone}"].rotation_quaternion'
        for i in range(4):
            keys[(path,i)] = [v for frame in frames for v in (frame,q[i])]
    ac.replace_keys(action, keys)


def write_body(ctx, name, poses, start=1, close=True):
    frames = list(range(start, start+len(poses)))
    rows = poses
    if close:
        frames.append(start+len(poses)); rows = poses+[poses[0]]
    old = bpy.data.actions.get(name)
    if old: bpy.data.actions.remove(old)
    action = b1.write_action(ctx, name, frames, rows)
    add_grip_keys(action, frames)
    return action


def body_report(ctx, poses, feet=None, cyclic=True):
    active = sum(max(math.degrees(poses[0][n][0].rotation_difference(p[n][0]).angle)
                     for p in poses) > 0.25 for n in b1.BODY)
    return {'samples':len(poses),'active_body_bones':active,
            'max_step_deg':b1.max_step_deg(poses,cyclic=cyclic)[0],
            'loop_seam_deg':round(b1.pose_angle(poses[-1],poses[0]),2) if cyclic else None,
            'right_elbow':elbow_report(ctx,poses,'r') if cyclic else None,
            'left_elbow':elbow_report(ctx,poses,'l') if cyclic else None,
            'grip':grip_report(ctx,poses), 'feet': feet or {}}


def save_blend():
    path = HERE / 'Fire_Siphoner_Actions.blend'
    backup(path)
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
    print('SAVED', path)
