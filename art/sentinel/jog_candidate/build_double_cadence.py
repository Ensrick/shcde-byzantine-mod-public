"""Two grounded leg strides per native Archer run cycle, as an alternate prototype.

The Archer carrier travels four tile sub-steps per run cycle versus two while
walking. Two copies of the grounded walk stride align pose travel to that
known 2:1 ratio without asking 0.8 m legs to double their reach.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import core_common as c

ctx = c.b1.Ctx()
assert ctx.uniform
walk = c.b1.sample(ctx, c.bpy.data.actions['Sentinel_Walk'], range(1, 33))
run = c.b1.sample(ctx, c.bpy.data.actions['Sentinel_Run'], range(1, 33))
poses = []
for i in range(32):
    k = (2 * i) % 32
    w, r = walk[k], run[k]
    pose = {}
    for bone in c.b1.BODY:
        region = c.b1.REGION[bone]
        if bone in c.b1.MOVE or region == 'legs':
            pose[bone] = (w[bone][0].copy(), w[bone][1].copy())
        elif region in ('spine', 'neck'):
            pose[bone] = (w[bone][0].slerp(r[bone][0], 0.55), w[bone][1].copy())
        else:
            pose[bone] = (r[bone][0].copy(), r[bone][1].copy())
    poses.append(pose)

sole_rows = []
pelvis_rows = []
for pose in poses:
    c.b1.apply_pose(ctx, pose)
    sole_rows.append({s: round(1000 * (c.b1.sole_min(ctx, s) - c.b1.GROUND_Z), 1) for s in 'lr'})
    pelvis_rows.append((c.RIG.matrix_world @ c.RIG.pose.bones['pelvis'].head).z)
plants = {'l': [[0, 7], [16, 23]], 'r': [[8, 15], [24, 31]]}
step = 2.592 / 32
feet = c.b1.check_feet(ctx, poses, step=(0, step, 0), cyclic=True, plants=plants)
near = sum(min(row.values()) <= 10 for row in sole_rows)
report = {'source': 'two retimed grounded Sentinel_Walk strides per Archer run cycle',
          'frames': 32, 'stride_cycles': 2, 'pose_travel_per_native_cycle_m': 2.592,
          'ground_step_per_render_sample_m': step,
          'native_carrier_translation': '4 tile moves / 16 phases; walking is 2 / 16',
          'near_ground_frames_10mm': near, 'sole_clearance_mm': sole_rows,
          'pelvis_vertical_range_mm': round(1000 * (max(pelvis_rows) - min(pelvis_rows)), 1),
          'feet': feet, 'body': c.body_report(ctx, poses, feet)}
assert near == 32 and feet['sole_min_mm'] >= 0.0, report
old = c.bpy.data.actions['Sentinel_Run']
old.name = 'Sentinel_Run_Original'
old.use_fake_user = True
action = c.write_body(ctx, 'Sentinel_Run', poses)
c.ac.play(c.RIG, action)
c.bpy.context.scene.frame_set(1)
out = HERE / 'Sentinel_Actions_Double_Cadence.blend'
c.bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
(HERE / 'double_cadence_report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
print('DOUBLE_CADENCE', json.dumps({k: v for k, v in report.items() if k != 'sole_clearance_mm'}))
