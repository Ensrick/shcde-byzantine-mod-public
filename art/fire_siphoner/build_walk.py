"""Append the heavy, two-handed Fire Thrower walk (16 phases + 16 x frames)."""
import json
import math
import sys
from pathlib import Path

from mathutils import Quaternion, Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
import core_common as c

ctx = c.b1.Ctx()
assert ctx.uniform
rest = c.rest_pose(ctx)
# This action is the base rig's already retargeted upright walk; it shares the
# rig and cadence of the approved B3/Vanguard movement work.
action, first, last = c.bpy.data.actions['Byzantine_Walk_Carry'], 0.0, 32.0
times = [first+(last-first)*i/32 for i in range(32)]
donor = c.b1.sample(ctx,action,times)
ref = donor[c.b1.closest_to_mean(donor)]
posture = {n:(rest[n][0] if c.b1.REGION[n].startswith('arm_') else ref[n][0]).copy()
           for n in c.b1.BODY}
loc = {n:ref[n][1].copy() for n in c.b1.MOVE}
keep = {'core':1.0,'legs':1.0,'spine':0.80,'neck':0.55,
        'arm_r':0.08,'arm_l':0.0}
poses = [c.b1.layer(p,ref,posture,keep,loc) for p in donor]
# Deliberate weight transfer: low pelvis, modest forward load, no exaggerated arm swing.
for i,pose in enumerate(poses):
    q,xyz=pose['pelvis']
    pulse=0.5*(1-math.cos(4*math.pi*i/32))
    pose['pelvis']=(q,xyz+Vector((0,-0.006,-0.008+0.005*pulse)))
    pose['hand_r']=(c.b2.WRIST_STRAIGHT.copy(),pose['hand_r'][1].copy())
speed=c.ground_speed(ctx,poses,0.035)
poses,feet=c.b1.lock_feet(ctx,poses,step_world=(0,speed,0),cyclic=True,
                           plant_height=0.035,plant_speed=0.020,ease=3)
poses=c.smooth_arms(poses)
poses,left_first=c.solve_left(ctx,poses,cyclic=True)
name='Fire_Siphoner_Walk'
c.write_body(ctx,name,poses)
report={'action':name,'source':'Byzantine_Walk_Carry (base rig, world-space retargeted)',
        'carrier':{'slots':'0-127 + 0x-127x','primary_phases':16,
                   'inbetweens':16,'facings':8,'updates_per_phase_about':3},
        'primary_frames':list(range(1,32,2)),
        'inbetween_frames':list(range(2,33,2)),
        'sample_times':[round(t,3) for t in times],
        'stride_m':round(speed*32,3),
        'metrics':c.body_report(ctx,poses,feet),
        'first_pass_left_roll_deg':[r['roll_deg'] for r in left_first],
        'first_pass_left_swivel_deg':[r['swivel_deg'] for r in left_first]}
path=c.HERE/'walk_report.json';c.backup(path)
path.write_text(json.dumps(report,indent=2),encoding='utf8')
c.ac.play(c.RIG,c.bpy.data.actions[name]);c.bpy.context.scene.frame_set(1)
c.save_blend()
print('WALK',json.dumps({k:v for k,v in report.items() if k not in ('sample_times','first_pass_left_roll_deg','first_pass_left_swivel_deg')}))
