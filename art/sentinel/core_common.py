"""Sentinel core-state helpers; all writable outputs stay in art/sentinel."""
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
sys.path[:0] = [str(ART / 'tools'), str(ART / 'hoplite' / 'actions'), str(ART / 'outfits')]
import anim_cookbook as ac
import b1_common as b1
import b2_common as b2
from outfit_common import backup

RIG = bpy.data.objects['Shared_Humanoid_CC0_Rig']
ROOT = bpy.data.objects['Shared_Humanoid_Height']
BOW_ORIGINAL = bpy.data.objects['Sentinel_Bow']
STRING_ORIGINAL = bpy.data.objects['Sentinel_Bowstring']
BOW = bpy.data.objects.get('Sentinel_Bow_Carry')
STRING = bpy.data.objects.get('Sentinel_Bowstring_Carry')
LOW_BOW = bpy.data.objects.get('Sentinel_Bow_Low_Carry')
LOW_STRING = bpy.data.objects.get('Sentinel_Bowstring_Low_Carry')
BACK = bpy.data.objects['Sentinel_Shield_Back']
HELD = bpy.data.objects['Sentinel_Shield_Held']
AXE = bpy.data.objects['Sentinel_Hand_Axe']
ARROW = bpy.data.objects['Sentinel_Arrow']
QUIVER = bpy.data.objects['Sentinel_Hip_Quiver']
GRIP = json.loads((HERE / 'grip' / 'power_grip_hand_local_b3.json').read_text('utf8'))
GUARD = json.loads((HERE / 'b3_guard.json').read_text('utf8'))


def guard_pose():
    return {n:(Quaternion(GUARD['rotation_quaternion'][n]),
               Vector(GUARD['location'].get(n, (0,0,0)))) for n in b1.BODY}


def attach_carry_bow(ctx):
    """Preserve Sol's original bow and bind a copy to B3 draw-1's one grip."""
    global BOW, STRING
    if BOW and STRING:
        return
    ac.play(RIG, bpy.data.actions['Sentinel_Shoot_Level'])
    bpy.context.scene.frame_set(1)
    relative = BOW_ORIGINAL.matrix_world.inverted() @ STRING_ORIGINAL.matrix_world
    BOW = BOW_ORIGINAL.copy(); BOW.data = BOW_ORIGINAL.data.copy()
    BOW.name = 'Sentinel_Bow_Carry'; bpy.context.scene.collection.objects.link(BOW)
    STRING = STRING_ORIGINAL.copy(); STRING.data = STRING_ORIGINAL.data.copy()
    STRING.name = 'Sentinel_Bowstring_Carry'; bpy.context.scene.collection.objects.link(STRING)
    if STRING.data.shape_keys:
        keys = STRING.data.shape_keys
        if keys.animation_data: keys.animation_data.action = None
        for key in keys.key_blocks:
            if key.name != 'Basis': key.value = 0.0
    b1.apply_pose(ctx, guard_pose())
    target = Matrix(GUARD['bow_matrix_world'])
    BOW.matrix_world = target
    STRING.matrix_world = target @ relative
    bpy.context.view_layer.update()


def low_bow_arm(ctx):
    """Straight-wrist left grip at the hip, with the bow upright by the leg."""
    pose, report = b2.place_hand_on_shaft(
        ctx, guard_pose(), 'l', Matrix.Translation(Vector((.32, -.09, 1.03))),
        Vector((.5, .15, 1.04)), rolls=np.arange(-180, 180, 30),
        swivels=np.arange(-180, 180, 20), limit=12)
    assert report['grip_miss_mm'] < .1 and report['wrist_bend_deg'] < 8, report
    return pose, report


def attach_low_carry_bow(ctx, arm_pose):
    """Own bow pair for walking and running; other Sentinel states keep their gear."""
    global LOW_BOW, LOW_STRING
    attach_carry_bow(ctx)
    b1.apply_pose(ctx, guard_pose())
    relative = BOW.matrix_world.inverted() @ STRING.matrix_world
    if not LOW_BOW:
        LOW_BOW = BOW.copy(); LOW_BOW.data = BOW.data.copy()
        LOW_BOW.name = 'Sentinel_Bow_Low_Carry'
        bpy.context.scene.collection.objects.link(LOW_BOW)
    if not LOW_STRING:
        LOW_STRING = STRING.copy(); LOW_STRING.data = STRING.data.copy()
        LOW_STRING.name = 'Sentinel_Bowstring_Low_Carry'
        bpy.context.scene.collection.objects.link(LOW_STRING)
    b1.apply_pose(ctx, arm_pose)
    palm = RIG.matrix_world @ RIG.pose.bones['hand_l'].matrix @ b2.palm_socket('l')
    LOW_BOW.matrix_world = palm
    LOW_STRING.matrix_world = palm @ relative
    bpy.context.view_layer.update()


def swing_low_arm(poses, arm_pose, degrees):
    """A continuous small fore-aft arm swing around the solved relaxed carry."""
    out = []
    for i, pose in enumerate(poses):
        row = dict(pose)
        turn = math.radians(degrees) * math.sin(2 * math.pi * i / len(poses))
        for n in ('upperarm_l', 'lowerarm_l', 'hand_l'):
            q, loc = arm_pose[n]
            if n == 'upperarm_l': q = Quaternion((1, 0, 0), turn) @ q
            elif n == 'lowerarm_l': q = Quaternion((1, 0, 0), -.24 * turn) @ q
            row[n] = (q, loc.copy())
        out.append(row)
    return out


def bow_report(ctx, poses):
    rows = []
    for pose in poses:
        b1.apply_pose(ctx, pose)
        world = LOW_BOW.matrix_world.copy()
        palm = RIG.matrix_world @ RIG.pose.bones['hand_l'].matrix @ b2.palm_socket('l')
        bottom = world @ Vector((0, 0, -.48))
        rows.append((world.translation.copy(), world.to_3x3().col[2].normalized(),
                     bottom.z, (palm.translation - world.translation).length))
    return {'grip_height_m': [round(min(r[0].z for r in rows), 3),
                               round(max(r[0].z for r in rows), 3)],
            'side_offset_m': [round(min(r[0].x for r in rows), 3),
                              round(max(r[0].x for r in rows), 3)],
            'vertical_axis_deg_max': round(max(math.degrees(r[1].angle(Vector((0,0,1)))) for r in rows), 2),
            'bottom_height_m_min': round(min(r[2] for r in rows), 3),
            'grip_miss_mm_max': round(max(r[3] for r in rows) * 1000, 2)}


def gear_core(low=False):
    for o in (BOW_ORIGINAL, STRING_ORIGINAL, HELD, AXE, ARROW, BOW, STRING, LOW_BOW, LOW_STRING):
        if o: o.hide_render = True
    for o in ((LOW_BOW, LOW_STRING) if low else (BOW, STRING)) + (BACK, QUIVER):
        if o: o.hide_render = False
    bpy.context.view_layer.update()


def ground_speed(ctx, poses, plant_height):
    rows = []
    for pose in poses:
        b1.apply_pose(ctx, pose)
        rows.append({s:(RIG.matrix_world @ RIG.pose.bones[f'foot_{s}'].head,
                        b1.sole_min(ctx,s)) for s in 'lr'})
    speeds = [rows[(i+1)%len(rows)][s][0].y-rows[i][s][0].y
              for i in range(len(rows)) for s in 'lr'
              if rows[i][s][1]-b1.GROUND_Z < plant_height
              and rows[(i+1)%len(rows)][s][1]-b1.GROUND_Z < plant_height]
    return statistics.median(speeds) if speeds else 0.0


def smooth_arms(poses, amount=0.30, passes=2):
    """Smooth each shoulder/elbow around the entire loop, including its seam."""
    out = poses
    for _ in range(passes):
        nxt = []
        for i,pose in enumerate(out):
            row = dict(pose)
            for n in ('upperarm_l','lowerarm_l','upperarm_r','lowerarm_r'):
                q,loc = pose[n]
                avg = out[(i-1)%len(out)][n][0].slerp(out[(i+1)%len(out)][n][0],.5)
                row[n] = (q.slerp(avg, amount), loc.copy())
            nxt.append(row)
        out = nxt
    return out


def add_digits(action, frames):
    keys = {}
    for right,raw in GRIP['digit_pose']['rotation_wxyz'].items():
        left = right[:-1]+'l'
        for name,q in ((right,raw),(left,(raw[0],raw[1],-raw[2],-raw[3]))):
            path=f'pose.bones["{name}"].rotation_quaternion'
            for j in range(4): keys[(path,j)] = [v for f in frames for v in (f,q[j])]
    ac.replace_keys(action,keys)


def write_body(ctx,name,poses,close=True):
    old=bpy.data.actions.get(name)
    if old:bpy.data.actions.remove(old)
    frames=list(range(1,len(poses)+1))
    rows=poses
    if close:
        frames.append(len(poses)+1); rows=poses+[poses[0]]
    action=b1.write_action(ctx,name,frames,rows)
    add_digits(action,frames)
    action.use_fake_user=True
    return action


def elbow_report(ctx,poses,side,cyclic=True):
    pts=[]
    for pose in poses:
        b1.apply_pose(ctx,pose)
        chest=(RIG.matrix_world @ RIG.pose.bones['spine_03'].matrix).inverted()
        pts.append(list(chest @ (RIG.matrix_world @ RIG.pose.bones[f'lowerarm_{side}'].head)))
    p=np.asarray(pts)
    step=np.linalg.norm(np.roll(p,-1,axis=0)-p,axis=1)*1000 if cyclic else np.linalg.norm(p[1:]-p[:-1],axis=1)*1000
    kink=np.linalg.norm(np.roll(p,-1,axis=0)-2*p+np.roll(p,1,axis=0),axis=1)*1000 if cyclic else np.linalg.norm(p[2:]-2*p[1:-1]+p[:-2],axis=1)*1000
    return {'step_mm_max':round(float(step.max()),1),'kink_mm_max':round(float(kink.max()),1),
            'seam_step_mm':round(float(step[-1]),1) if cyclic else None}


def body_report(ctx,poses,feet=None,cyclic=True):
    active=sum(max(math.degrees(poses[0][n][0].rotation_difference(p[n][0]).angle) for p in poses)>0.5 for n in b1.BODY)
    return {'samples':len(poses),'active_body_bones':active,
            'max_step_deg':b1.max_step_deg(poses,cyclic=cyclic)[0],
            'loop_seam_deg':round(b1.pose_angle(poses[-1],poses[0]),2) if cyclic else None,
            'left_elbow':elbow_report(ctx,poses,'l',cyclic),
            'right_elbow':elbow_report(ctx,poses,'r',cyclic),
            'feet':feet or {}}


def save():
    path=HERE/'Sentinel_Actions.blend'
    backup(path)
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
    print('SAVED',path)
