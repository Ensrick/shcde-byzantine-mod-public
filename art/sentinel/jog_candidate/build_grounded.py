"""Build an isolated grounded Sentinel jog from the existing walk and run actions.

The approved walk supplies planted legs and pelvis travel. The existing jog
supplies arm carriage and a restrained upper-body lean. Nothing is saved back
to Sentinel_Actions.blend.
"""
import json
import sys
from pathlib import Path

from mathutils import Quaternion

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import core_common as c

ctx = c.b1.Ctx()
assert ctx.uniform
walk = c.b1.sample(ctx, c.bpy.data.actions['Sentinel_Walk'], range(1, 33))
run = c.b1.sample(ctx, c.bpy.data.actions['Sentinel_Run'], range(1, 33))
poses = []
for w, r in zip(walk, run):
    row = {}
    for bone in c.b1.BODY:
        region = c.b1.REGION[bone]
        if bone in c.b1.MOVE or region == 'legs':
            row[bone] = (w[bone][0].copy(), w[bone][1].copy())
        elif region in ('spine', 'neck'):
            row[bone] = (w[bone][0].slerp(r[bone][0], 0.55), w[bone][1].copy())
        else:
            row[bone] = (r[bone][0].copy(), r[bone][1].copy())
    poses.append(row)

feet = c.b1.check_feet(ctx, poses, step=(0.0, 1.296 / 32, 0.0), cyclic=True,
                       plants={'l': [[1, 15]], 'r': [[17, 31]]})
sole = []
pelvis = []
for pose in poses:
    c.b1.apply_pose(ctx, pose)
    sole.append({side: round(1000 * (c.b1.sole_min(ctx, side) - c.b1.GROUND_Z), 1) for side in 'lr'})
    pelvis.append((c.RIG.matrix_world @ c.RIG.pose.bones['pelvis'].head).z)
assert all(min(row.values()) < 4.0 for row in sole), sole
assert feet['sole_min_mm'] >= 0.0 and feet['planted_drift_mm'] < 2.0, feet
assert max(pelvis) - min(pelvis) < 0.07, pelvis
old = c.bpy.data.actions['Sentinel_Run']
old.name = 'Sentinel_Run_Original'
old.use_fake_user = True
action = c.write_body(ctx, 'Sentinel_Run', poses)
c.ac.play(c.RIG, action)
c.bpy.context.scene.frame_set(1)
out = HERE / 'Sentinel_Actions_Grounded.blend'
c.bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
report = {
    'candidate': str(out), 'source': 'Sentinel_Walk lower-body contact + Sentinel_Run upper-body carry',
    'frames': len(poses), 'stride_m': 1.296,
    'feet': feet, 'sole_clearance_mm': sole,
    'pelvis_vertical_range_mm': round(1000 * (max(pelvis) - min(pelvis)), 1),
    'body': c.body_report(ctx, poses, feet),
    'scope': 'Sentinel_Run action only; no runtime files or installed art changed',
}
(HERE / 'grounded_report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
print('GROUNDED', json.dumps({k: v for k, v in report.items() if k != 'sole_clearance_mm'}))
