"""Sixth-list Archer melee: point-first axe stab and a different cutting blow.

Adapt reviewed Varangian B3 sword-lunge and hand-axe-cut poses to the Archer's
short primary and alternate tables. Source files and the B3 shot stay read-only.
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

axe_src = json.loads((ART / 'varangian' / 'b3' / 'data' / 'one_hand_axe.json').read_text('utf8'))
sword_src = json.loads((ART / 'varangian' / 'b3' / 'data' / 'sword_shield.json').read_text('utf8'))
cut = axe_src['actions']['Varangian_B3_Hand_Axe_Cut']
lunge = sword_src['actions']['Varangian_B3_Sword_Lunge']
ctx = b1.Ctx()
rig = c.RIG


def body(entry):
    rot, loc = entry['rotation_quaternion'], entry['location']
    return [{n: (Quaternion(rot[n][i]), Vector(loc[n][i]) if n in loc else Vector())
             for n in b1.BODY} for i in range(len(entry['frames']))]


def mat(entry):
    return [Matrix(m) for m in entry['props_armature_space']['shield']]


def sample_mat(mats, t):
    i = min(int(math.floor(t)), len(mats) - 1)
    j = min(i + 1, len(mats) - 1)
    u = t - i
    return Matrix.Translation(mats[i].translation.lerp(mats[j].translation, u)) @ (
        mats[i].to_quaternion().slerp(mats[j].to_quaternion(), u).to_matrix().to_4x4())


cut_pose, lunge_pose = body(cut), body(lunge)
cut_shield, lunge_shield = mat(cut), mat(lunge)
guard, guard_shield = cut_pose[0], cut_shield[0]

# Primary carrier order is 1,2,3,4,5,6,6,6,5,4,3,2.  The first blow takes
# the sword-lunge's point-first right arm, but keeps the Sentinel's beaked axe.
# Phase 5 is the Archer's actual sound/contact beat.  Reversing 5..1 supplies
# the stock recovery and returns the lead foot without a seam.
primary = [guard,
           b1.interp(lunge_pose, .7),
           b1.interp(lunge_pose, 2.4),
           b1.interp(lunge_pose, 4.5),
           b1.interp(lunge_pose, 6),
           b1.interp(lunge_pose, 7)]
# Divide the short drive evenly between phases 4 and 5: the carrier has no
# additional in-between here, and the source's full sword lunge is too fast.
for bone in ('upperarm_r', 'lowerarm_r', 'hand_r'):
    q, loc = primary[3][bone]
    primary[3][bone] = (q.slerp(primary[4][bone][0], .30), loc.copy())
primary_shield = [guard_shield, sample_mat(lunge_shield, .7), sample_mat(lunge_shield, 2.4),
                  sample_mat(lunge_shield, 4.5), sample_mat(lunge_shield, 6),
                  sample_mat(lunge_shield, 7)]

# The alternate carrier order is 1,10,11,12,11,10.  It has only one authored
# wind-up frame.  Use the B3 hand-axe diagonal cut, stepping onto the lead foot
# at its phase-11 contact, then playing the follow-through back to guard.
wind = b1.interp(cut_pose, 3.2)
contact = b1.interp(cut_pose, 6)
follow = b1.interp(cut_pose, 7.5)
# The alternate is a compact diagonal cut, because its carrier table has just
# guard -> wind-up -> contact -> follow. Keep the B3 turned-away chest and
# weight-back stance at phase 10, and split the axe-arm travel across its two
# displayed steps instead of teleporting to the full overhead pose.
for bone in ('upperarm_r', 'lowerarm_r', 'hand_r'):
    q, loc = guard[bone]
    wind[bone] = (q.slerp(contact[bone][0], .48), loc.copy())
wind_shield = sample_mat(cut_shield, 3.2)
contact_shield = sample_mat(cut_shield, 6)
follow_shield = sample_mat(cut_shield, 7.5)
poses = primary + [b1.interp([primary[-1], wind], u) for u in (.25, .5, .75)] + [wind, contact, follow]
shields = primary_shield + [Matrix.Translation(primary_shield[-1].translation.lerp(wind_shield.translation, u)) @
                            primary_shield[-1].to_quaternion().slerp(wind_shield.to_quaternion(), u).to_matrix().to_4x4()
                            for u in (.25, .5, .75)] + [wind_shield, contact_shield, follow_shield]
assert len(poses) == len(shields) == 12

old = bpy.data.actions.get('Sentinel_Melee')
if old:
    bpy.data.actions.remove(old)
action = b1.write_action(ctx, 'Sentinel_Melee', range(1, 13), poses)
c.add_digits(action, range(1, 13))

# The Sentinel round shield mesh has its boss on local -Y, whereas the B3
# shield faces +Y.  Turn the board mesh 180 degrees while following the B3
# front-facing path.  The original held object stays available for old states.
shield = bpy.data.objects.get('Sentinel_Shield_Held_Melee')
if not shield:
    original = bpy.data.objects['Sentinel_Shield_Held']
    shield = original.copy()
    shield.data = original.data.copy()
    shield.name = 'Sentinel_Shield_Held_Melee'
    bpy.context.scene.collection.objects.link(shield)
shield.parent = rig
shield.parent_type = 'OBJECT'
shield.parent_bone = ''
shield.matrix_parent_inverse = Matrix.Identity(4)
shield.rotation_mode = 'QUATERNION'
flip = Matrix.Rotation(math.pi, 4, 'Z')
keys = {}
for phase, board in enumerate(shields, 1):
    local = board @ flip
    q = local.to_quaternion()
    for i in range(3):
        keys.setdefault(('location', i), []).extend((phase, local.translation[i]))
    for i in range(4):
        keys.setdefault(('rotation_quaternion', i), []).extend((phase, q[i]))
old = bpy.data.actions.get('Sentinel_Shield_Held_Melee_Path')
if old:
    bpy.data.actions.remove(old)
shield_action = ac.write_keys('Sentinel_Shield_Held_Melee_Path', shield, keys)
shield_action.use_fake_user = True
ac.play(shield, shield_action)
shield.hide_render = True

active = sum(max(math.degrees(poses[0][n][0].rotation_difference(p[n][0]).angle)
                 for p in poses) > .5 for n in b1.BODY)
feet = []
for pose in poses:
    b1.apply_pose(ctx, pose)
    feet.append((rig.matrix_world @ rig.pose.bones['foot_l'].head).copy())
step, after = b1.max_step_deg(poses)
orders = {'stab': [1, 2, 3, 4, 5, 6, 6, 6, 5, 4, 3, 2],
          'swing': [1, 10, 11, 12, 11, 10]}
report = {
    'sources': ['art/varangian/b3/data/sword_shield.json',
                'art/varangian/b3/data/one_hand_axe.json'],
    'carrier': 'Archer melee 792-887, four updates per table entry',
    'contacts': {'stab': 5, 'swing': 11},
    'active_body_bones': active, 'max_phase_step_deg': step,
    'max_step_after_phase': after + 1 if after is not None else None,
    'lead_foot_travel_m': round(max((p - feet[0]).length for p in feet), 3),
    'max_playback_step_deg': {k: round(max(b1.pose_angle(poses[a - 1], poses[b - 1])
                                            for a, b in zip(order, order[1:])), 2)
                              for k, order in orders.items()},
}
path = HERE / 'melee_b3_report.json'
c.backup(path)
path.write_text(json.dumps(report, indent=2), encoding='utf8')
c.save()
print('SENTINEL_MELEE_B3', json.dumps(report))
