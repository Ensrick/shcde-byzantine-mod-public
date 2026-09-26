"""Sixth-list Vanguard sword attacks, adapted from the reviewed Varangian B3 poses.

The source JSON is read-only.  This writes new actions into the existing Vanguard
blend so its throw and all later core states remain available.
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
import b1_common as b1
import core_common as c
import anim_cookbook as ac

source = json.loads((ART / 'varangian' / 'b3' / 'data' / 'sword_shield.json').read_text('utf8'))
ctx = b1.Ctx()
rig = c.RIG
scene = bpy.context.scene


def poses_from(entry):
    rotations, locations = entry['rotation_quaternion'], entry['location']
    return [{n: (Quaternion(rotations[n][i]), Vector(locations[n][i]) if n in locations else Vector())
             for n in b1.BODY} for i in range(len(entry['frames']))]


def matrix_from(rows):
    return Matrix(rows)


def lerp_matrix(a, b, t):
    return Matrix.Translation(a.translation.lerp(b.translation, t)) @ a.to_quaternion().slerp(
        b.to_quaternion(), t).to_matrix().to_4x4()


def sample_matrix(mats, t):
    i = min(int(math.floor(t)), len(mats) - 1)
    j = min(i + 1, len(mats) - 1)
    return lerp_matrix(mats[i], mats[j], t - i)


# Source contact 7 -> carrier contact 12.  The extra phases ease the wind-up,
# preserve two in-betweens through the strike, and give the rear foot time to
# recover before the next block starts.
times = (0, .45, 1.1, 1.6, 2.2, 2.8, 3.3, 3.7, 4.2, 4.8, 5.4, 6,
         7.5, 8.8, 10, 11)
cut_entry = source['actions']['Varangian_B3_Sword_Cut']
lunge_entry = source['actions']['Varangian_B3_Sword_Lunge']
cut_base, lunge_base = poses_from(cut_entry), poses_from(lunge_entry)

# Both blows commit on a stepping lead foot.  The B3 cut's upper body, sword
# and shield are retained; the B3 lunge supplies a grounded step under it.
lower = {'root', 'pelvis', 'thigh_l', 'thigh_r', 'calf_l', 'calf_r',
         'foot_l', 'foot_r', 'ball_l', 'ball_r', 'ball_leaf_l', 'ball_leaf_r'}
cut_step = [{n: (lunge_base[i] if n in lower else cut_base[i])[n]
             for n in b1.BODY} for i in range(12)]

guard = lunge_base[0]
specs = (
    ('sword_thrust', 'Vanguard_Sword_Thrust', lunge_base, lunge_entry, 1),
    ('sword_swing', 'Vanguard_Sword_Swing', cut_step, cut_entry, 17),
)
shield_paths = {}
report = {'source': 'art/varangian/b3/data/sword_shield.json', 'carrier': 'Skirmisher',
          'contacts': {'sword_thrust': 12, 'sword_swing': 28}, 'actions': {}}

for label, name, base, entry, first in specs:
    poses = [b1.interp(base, t) for t in times]
    poses[-1] = {n: (q.copy(), p.copy()) for n, (q, p) in guard.items()}
    old = bpy.data.actions.get(name)
    if old:
        bpy.data.actions.remove(old)
    frames = list(range(first, first + 16))
    action = b1.write_action(ctx, name, frames, poses)
    c.add_grip_keys(action, frames)
    shield_mats = [matrix_from(x) for x in entry['props_armature_space']['shield']]
    path = [sample_matrix(shield_mats, t) for t in times]
    path[-1] = matrix_from(lunge_entry['props_armature_space']['shield'][0])
    shield_paths[label] = (frames, path)
    active = sum(max(math.degrees(poses[0][n][0].rotation_difference(p[n][0]).angle)
                     for p in poses) > .5 for n in b1.BODY)
    step, at = b1.max_step_deg(poses)
    lead = []
    for pose in poses:
        b1.apply_pose(ctx, pose)
        lead.append((rig.matrix_world @ rig.pose.bones['foot_l'].head).copy())
    report['actions'][label] = {
        'frames': frames, 'active_body_bones': active, 'max_step_deg': step,
        'max_step_after_phase': first + at if at is not None else None,
        'lead_foot_travel_m': round(max((v - lead[0]).length for v in lead), 3),
        'loop_seam_deg': round(b1.pose_angle(poses[-1], guard), 3),
    }

# The existing kite mesh is used in its original guard attachment by walking,
# idle, throw and deaths.  A rig-parented copy receives the B3 shield board
# path for melee; the board's +Y face is shared by the B3 round and kite meshes.
attack_shield = bpy.data.objects.get('Vanguard_Kite_Shield_Melee')
if not attack_shield:
    attack_shield = c.SHIELD.copy()
    attack_shield.data = c.SHIELD.data.copy()
    attack_shield.name = 'Vanguard_Kite_Shield_Melee'
    scene.collection.objects.link(attack_shield)
attack_shield.parent = rig
attack_shield.parent_type = 'OBJECT'
attack_shield.parent_bone = ''
attack_shield.matrix_parent_inverse = Matrix.Identity(4)
attack_shield.rotation_mode = 'QUATERNION'
keys = {}
for label, (frames, mats) in shield_paths.items():
    for f, mat in zip(frames, mats):
        q = mat.to_quaternion()
        for i in range(3):
            keys.setdefault(('location', i), []).extend((f, mat.translation[i]))
        for i in range(4):
            keys.setdefault(('rotation_quaternion', i), []).extend((f, q[i]))
old = bpy.data.actions.get('Vanguard_Kite_Shield_Melee_Path')
if old:
    bpy.data.actions.remove(old)
shield_action = ac.write_keys('Vanguard_Kite_Shield_Melee_Path', attack_shield, keys)
shield_action.use_fake_user = True
ac.play(attack_shield, shield_action)
attack_shield.hide_render = True

report_path = HERE / 'melee_b3_report.json'
c.backup(report_path)
report_path.write_text(json.dumps(report, indent=2), encoding='utf8')
blend = HERE / 'Vanguard_Actions.blend'
c.backup(blend)
bpy.ops.wm.save_as_mainfile(filepath=str(blend), compress=True)
print('VANGUARD_MELEE_B3', json.dumps(report))
