"""Vanguard core-state helpers; all paths and new actions stay in this folder."""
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
from outfit_common import backup

RIG = bpy.data.objects['Shared_Humanoid_CC0_Rig']
ROOT = bpy.data.objects['Shared_Humanoid_Height']
GRIP = json.loads((HERE / 'grip' / 'power_grip_hand_local_b3.json').read_text('utf8'))
FRAMES = json.loads((HERE / 'attachment_frames_vanguard.json').read_text('utf8'))
PALM = GRIP['body_sockets']['right_palm_power_grip']
SWORD = bpy.data.objects['Vanguard_Sword']
JAVELIN = bpy.data.objects['Vanguard_Javelin_Throw']
SHIELD = bpy.data.objects['Vanguard_Kite_Shield']
SPARES = [bpy.data.objects[f'Vanguard_Javelin_Left_{c}'] for c in 'ABC']


def guard_pose(ctx, kit):
    name = 'Vanguard_Throw' if kit == 'javelin' else 'Vanguard_Sword_Thrust'
    action = bpy.data.actions[name]
    if kit == 'javelin':
        ready, cock = b1.sample(ctx, action, [1, 12])
        # The existing throw's phase 12 is its sound right-hand over-shoulder
        # grip. Use only those arm channels so the gait starts grounded.
        for n in ('upperarm_r','lowerarm_r','hand_r'):
            ready[n] = cock[n]
        return ready
    return b1.sample(ctx, action, [1])[0]


def speed(ctx, poses, height=0.025):
    rows = []
    for pose in poses:
        b1.apply_pose(ctx, pose)
        rows.append({s: (ctx.rig.matrix_world @ ctx.rig.pose.bones[f'foot_{s}'].head,
                         b1.sole_min(ctx, s)) for s in 'lr'})
    v = [rows[(i+1) % len(rows)][s][0].y - rows[i][s][0].y
         for i in range(len(rows)) for s in 'lr'
         if rows[i][s][1] - b1.GROUND_Z < height and rows[(i+1) % len(rows)][s][1] - b1.GROUND_Z < height]
    return statistics.median(v) if v else 0.0


def smooth_arm_loop(poses, amount=0.3, passes=2):
    """Cyclic, deterministic arm smoothing; avoids the independent solve's elbow hop.

    Like B3's smooth-loop arm solve, the arm is fitted over the whole cycle,
    including the seam. The grip stays on the hand's socket and the wrist is
    straight in every sample.
    """
    bones = ('upperarm_r', 'lowerarm_r', 'upperarm_l', 'lowerarm_l')
    out = poses
    for _ in range(passes):
        nxt = []
        for i, pose in enumerate(out):
            row = dict(pose)
            for n in bones:
                q, loc = pose[n]
                prev = out[(i-1) % len(out)][n][0]
                following = out[(i+1) % len(out)][n][0]
                avg = prev.slerp(following, 0.5)
                row[n] = (q.slerp(avg, amount), loc.copy())
            nxt.append(row)
        out = nxt
    return out


def elbow_path(ctx, poses, side='r', cyclic=True):
    pts = []
    for pose in poses:
        b1.apply_pose(ctx, pose)
        chest = (ctx.rig.matrix_world @ ctx.rig.pose.bones['spine_03'].matrix).inverted()
        pts.append(list(chest @ (ctx.rig.matrix_world @ ctx.rig.pose.bones[f'lowerarm_{side}'].head)))
    p = np.asarray(pts)
    step = np.linalg.norm(np.roll(p, -1, axis=0) - p, axis=1) * 1000
    kink = np.linalg.norm(np.roll(p, -1, axis=0) - 2*p + np.roll(p, 1, axis=0), axis=1) * 1000
    return {'step_mm_max': round(float(step.max()), 1), 'kink_mm_max': round(float(kink.max()), 1),
            'seam_step_mm': round(float(step[-1]), 1)}


def add_grip_keys(action, frames):
    keys = {}
    for n, raw in GRIP['digit_pose']['rotation_wxyz'].items():
        path = f'pose.bones["{n}"].rotation_quaternion'
        for i in range(4):
            keys[(path, i)] = [v for f in frames for v in (f, raw[i])]
    ac.replace_keys(action, keys)


def write_body(ctx, name, poses):
    frames = list(range(1, len(poses)+1)) + [len(poses)+1]
    action = b1.write_action(ctx, name, frames, poses + [poses[0]])
    add_grip_keys(action, frames)
    return action


def socket_path(ctx, poses, name, closure=0):
    """New local object action follows the right palm, keeping its shaft in the fist."""
    keys = {}
    prev_q = None
    for frame, pose in enumerate(poses + [poses[closure]], 1):
        b1.apply_pose(ctx, pose)
        world = sockets.body_socket_world(ctx.rig, 'hand_r', PALM)
        local = ROOT.matrix_world.inverted() @ world
        q = local.to_quaternion()
        if prev_q and prev_q.dot(q) < 0:
            q.negate()
        prev_q = q.copy()
        for i in range(3):
            keys.setdefault(('location', i), []).extend((frame, local.translation[i]))
        for i in range(4):
            keys.setdefault(('rotation_quaternion', i), []).extend((frame, q[i]))
    action = ac.write_keys(name, JAVELIN, keys)
    action.use_fake_user = True
    return action


def gear(kit):
    SHIELD.hide_render = False
    SWORD.hide_render = kit == 'javelin'
    JAVELIN.hide_render = kit != 'javelin'
    for obj in SPARES:
        obj.hide_render = kit != 'javelin' or obj == SPARES[0]
    bpy.context.view_layer.update()


def report_pose(ctx, poses, foot=None):
    moving = sum(max(math.degrees(poses[0][n][0].rotation_difference(p[n][0]).angle)
                     for p in poses) > 0.5 for n in b1.BODY)
    return {'samples': len(poses), 'active_body_bones': moving,
            'max_step_deg': b1.max_step_deg(poses, cyclic=True)[0],
            'right_elbow': elbow_path(ctx, poses), 'left_elbow': elbow_path(ctx, poses, 'l'),
            'feet': foot or {}}
