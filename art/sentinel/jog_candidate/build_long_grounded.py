"""Prototype lower-bounce Sentinel jog that retains the original run leg path.

Unlike build_grounded.py, this does not substitute walking legs. It lowers the
high airborne part of the run, then solves the leading leg back to the ground.
It writes a separate Blender candidate and never changes the installed art.
"""
import json
import sys
from pathlib import Path
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import core_common as c

ctx = c.b1.Ctx()
assert ctx.uniform
original = c.b1.sample(ctx, c.bpy.data.actions['Sentinel_Run'], range(1, 33))
raw = []
for pose in original:
    c.b1.apply_pose(ctx, pose)
    sole = {side: c.b1.sole_min(ctx, side) for side in 'lr'}
    pelvis = (c.RIG.matrix_world @ c.RIG.pose.bones['pelvis'].head).z
    stance = min(sole, key=sole.get)
    raw.append({'pelvis': pelvis, 'sole': sole, 'stance': stance,
                'contact_height': pelvis + c.b1.CONTACT_Z - sole[stance]})

def smoothed(i):
    weights = (1, 2, 3, 2, 1)
    return sum(raw[(i+d) % 32]['contact_height'] * w
               for d, w in zip((-2, -1, 0, 1, 2), weights)) / sum(weights)

poses = []
for i, pose in enumerate(original):
    target = smoothed(i)
    out = dict(pose)
    out['pelvis'] = (pose['pelvis'][0].copy(),
                     pose['pelvis'][1] + c.b1.pelvis_shift(ctx, pose, target - raw[i]['pelvis']))
    c.b1.apply_pose(ctx, out)
    stance = raw[i]['stance']
    ankle = c.RIG.matrix_world @ c.RIG.pose.bones[f'foot_{stance}'].head
    out = c.b1.place_feet(ctx, out, {stance: ankle}, planted=(stance,))
    poses.append(out)

sole_rows = []
pelvis_rows = []
for pose in poses:
    c.b1.apply_pose(ctx, pose)
    sole_rows.append({s: round(1000 * (c.b1.sole_min(ctx, s) - c.b1.GROUND_Z), 1) for s in 'lr'})
    pelvis_rows.append((c.RIG.matrix_world @ c.RIG.pose.bones['pelvis'].head).z)
near = sum(min(row.values()) <= 10 for row in sole_rows)
feet = c.b1.check_feet(ctx, poses, cyclic=True)
report = {
    'source': 'Sentinel_Run original legs/arms with contact-height pelvis correction and stance-leg IK',
    'frames': 32, 'near_ground_frames_10mm': near,
    'sole_clearance_mm': sole_rows,
    'pelvis_vertical_range_mm': round(1000 * (max(pelvis_rows) - min(pelvis_rows)), 1),
    'pelvis_max_step_mm': round(1000 * max(abs(pelvis_rows[(i+1) % 32] - pelvis_rows[i]) for i in range(32)), 1),
    'feet': feet, 'body': c.body_report(ctx, poses, feet),
    'previous_run_extrapolated_stride_m': 1.704,
    'note': '1.704m came from only 3-4 planted samples per foot; not a measured full-cycle travel distance.',
}
assert near == 32 and feet['sole_min_mm'] >= 0.0, report
old = c.bpy.data.actions['Sentinel_Run']
old.name = 'Sentinel_Run_Original'
old.use_fake_user = True
action = c.write_body(ctx, 'Sentinel_Run', poses)
c.ac.play(c.RIG, action)
c.bpy.context.scene.frame_set(1)
out = HERE / 'Sentinel_Actions_Long_Grounded.blend'
c.bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
(HERE / 'long_grounded_report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
print('LONG_GROUNDED', json.dumps({k: v for k, v in report.items() if k != 'sole_clearance_mm'}))
